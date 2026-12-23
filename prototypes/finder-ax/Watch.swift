import AppKit
import ApplicationServices
import Darwin
import CryptoKit

// Opaque references captured by the isolated creator, never discovered by scanning Finder.
struct OwnedWindow {
    let number: Int
    let tabID: String
    let window, tabs, tab, list, row, link: AXUIElement
}
final class Epoch: @unchecked Sendable {
    private let lock = NSLock()
    private var counter: UInt64 = 0
    private var active = false
    private var beat = 0.0
    func pulse() { lock.lock(); beat = ProcessInfo.processInfo.systemUptime; lock.unlock() }
    private var done = false
    func invalidate() { lock.lock(); defer {lock.unlock()}; counter &+= 1 }
    func ready() { lock.lock(); active = true; lock.unlock() }
    func matches(_ n: UInt64) -> Bool {
        lock.lock(); defer {lock.unlock()}; return active && !done && n == counter && ProcessInfo.processInfo.systemUptime - beat < 0.25
    }
    func close() { lock.lock(); done = true; lock.unlock() }
    var closed: Bool { lock.lock(); defer {lock.unlock()}; return done }
}

// Deliver notifications even while the main thread waits for the JXA subprocess.
// The callback discards the sender without querying it, including on loss of focus.
private final class Feed: @unchecked Sendable {
    let epoch = Epoch()
    let started = DispatchSemaphore(value: 0)
    let pid: pid_t
    let a,b: OwnedWindow
    init(_ pid: pid_t,_ a: OwnedWindow,_ b: OwnedWindow) {
        self.pid=pid; self.a=a; self.b=b
    }
    func serve() {
        defer { epoch.close() }
        var obs: AXObserver?
        let callback: AXObserverCallback = { _,_,_,ctx in
            if let ctx { Unmanaged<Epoch>.fromOpaque(ctx).takeUnretainedValue().invalidate() }
        }
        guard AXObserverCreate(pid,callback,&obs) == .success, let obs else {return}
        let source = AXObserverGetRunLoopSource(obs)
        let loop = CFRunLoopGetCurrent()
        CFRunLoopAddSource(loop,source,.defaultMode)
        defer { CFRunLoopRemoveSource(loop,source,.defaultMode); withExtendedLifetime(obs) {} }
        func add(_ el: AXUIElement,_ names: [String]) -> Bool {
            names.allSatisfy {
                AXObserverAddNotification(obs,el,$0 as CFString,
                    Unmanaged.passUnretained(epoch).toOpaque()) == .success
            }
        }
        guard add(AXUIElementCreateApplication(pid),["AXFocusedWindowChanged",
            "AXMainWindowChanged","AXApplicationDeactivated","AXWindowCreated"]) else {return}
        for w in [a,b] {
            guard add(w.window,["AXUIElementDestroyed","AXTitleChanged","AXWindowMiniaturized"]),
                add(w.tabs,["AXSelectedChildrenChanged"]),
                add(w.tab,["AXUIElementDestroyed"]),
                add(w.list,["AXUIElementDestroyed"]) else {return}
        }
        guard add(b.list,["AXSelectedRowsChanged"]) else {return}
        epoch.pulse(); epoch.ready(); started.signal()
        while !epoch.closed {
            let code = CFRunLoopRunInMode(.defaultMode,0.025,false)
            epoch.pulse()
            if code == .finished || code == .stopped { return }
        }
    }
}

private func belongs(_ e: AXUIElement, _ pid: pid_t) -> Bool {
    var p: pid_t = -1
    return AXUIElementGetPid(e,&p) == .success && p == pid
}
private func get(_ e: AXUIElement,_ name: String) -> CFTypeRef? {
    var v: CFTypeRef?
    guard AXUIElementCopyAttributeValue(e,name as CFString,&v) == .success else {return nil}
    return v
}
private func same(_ value: CFTypeRef?, _ wanted: AXUIElement) -> Bool {
    guard let value, CFGetTypeID(value) == AXUIElementGetTypeID() else { return false }
    return CFEqual(value,wanted)
}
private func fixture(_ id: Identity,_ digest: String) -> Bool {
    guard let bytes = try? Data(contentsOf:URL(fileURLWithPath:id.path)) else {return false}
    return SHA256.hash(data:bytes).map { String(format:"%02x",$0) }.joined() == digest
}

@MainActor final class FinderGuard {
    private let target: Binding, feed: Feed, process: NSRunningApplication
    private let permitted: () -> Bool
    private let once = Attempt()
    private let script: URL, hash: Data, uid: uid_t
    private var used = false
    init?(_ t: Binding, a: OwnedWindow,b: OwnedWindow, testUID: uid_t,
          compiled: URL, digest: Data, isolatedOwner: @escaping () -> Bool) {
        guard testUID > 501, getuid() == testUID, geteuid() == testUID,
              isolatedOwner(), AXIsProcessTrusted(), t.generation == 0,
              let process = NSRunningApplication(processIdentifier:t.pid),
              process.bundleIdentifier == "com.apple.finder",
              process.bundleURL?.path == "/System/Library/CoreServices/Finder.app",
              process.isActive, !process.isTerminated,
              a.number == t.windowA, b.number == t.windowB, !CFEqual(a.window,b.window),
              a.tabID == t.tabA, b.tabID == t.tabB,
              [a,b].allSatisfy({ w in [w.window,w.tabs,w.tab,w.list,w.row,w.link].allSatisfy {
                  belongs($0,t.pid)
              }}), t.valid(),
              fixture(t.fileA,"248b8504d9ff66253e8ec87b7b07751eef1935b55a4378d861d746130cff9e42"),
              fixture(t.fileB,"81767d6a75eef498916337c2201f71f7b79ddfee6b0a948e85f702f0509024fb")
        else {return nil}
        self.process=process; target=t; permitted=isolatedOwner
        script=compiled; hash=digest; uid=testUID
        let f = Feed(t.pid,a,b); feed=f
        Thread.detachNewThread { f.serve() }
        guard f.started.wait(timeout:.now()+1) == .success,
              sample()?.emptyA == true else { f.epoch.close(); return nil }
    }
    deinit { feed.epoch.close() }
    private func live() -> Bool {
        permitted() && feed.epoch.matches(target.generation) && !process.isTerminated &&
        process.isActive && AXIsProcessTrusted() &&
        NSWorkspace.shared.frontmostApplication?.processIdentifier == target.pid
    }
    private func read(_ w: OwnedWindow, _ dir: Identity,_ file: Identity,
                      main: Bool) -> (Bool,BoundRow?)? {
        let folderURL = URL(fileURLWithPath:dir.path,isDirectory:true)
        guard live(), belongs(w.window,target.pid),
              get(w.window,"AXRole") as? String == "AXWindow",
              get(w.window,"AXSubrole") as? String == "AXStandardWindow",
              get(w.window,"AXMain") as? Bool == main,
              get(w.window,"AXModal") as? Bool == false,
              get(w.list,"AXFocused") as? Bool == main,
              get(w.window,"AXMinimized") as? Bool == false,
              let doc = get(w.window,"AXDocument") as? String,
              doc == folderURL.absoluteString,
              let observed = URL(string:doc),
              let folder = Identity(observed,folder:true), folder == dir,
              [w.tabs,w.tab,w.list,w.row,w.link].allSatisfy({
                  belongs($0,target.pid) && same(get($0,"AXWindow"),w.window)
              }),
              let tabs = get(w.tabs,"AXTabs") as? [AXUIElement],
              tabs.count == 1, same(tabs.first,w.tab),
              get(w.tab,"AXValue") as? Int == 1,
              let selected = get(w.list,"AXSelectedRows") as? [AXUIElement], live()
        else {return nil}
        if selected.isEmpty {return (true,nil)}
        guard main, selected.count == 1, same(selected.first,w.row),
              let visible = get(w.list,"AXVisibleRows") as? [AXUIElement],
              visible.contains(where:{CFEqual($0,w.row)}),
              get(w.row,"AXSelected") as? Bool == true,
              same(get(w.link,"AXParent"),w.row),
              let url = get(w.link,"AXURL") as? URL,
              url.absoluteString == URL(fileURLWithPath:file.path).absoluteString,
              let actual = Identity(url), actual == file, live() else {return nil}
        return (false,BoundRow(window:w.number,folder:folder,file:actual))
    }
    private func sample() -> Sample? {
        guard live(), target.valid(),
              let a = read(feed.a,target.folderA,target.fileA,main:true),
              read(feed.b,target.folderB,target.fileB,main:false)?.0 == true,
              get(feed.a.window,"AXMain") as? Bool == true, live() else {return nil}
        return Sample(binding:target,emptyA:a.0,row:a.1)
    }
    func selectOnce() -> Outcome {
        guard !used else {return .stopped}
        used=true
        defer { feed.epoch.close() }
        return nativeAttempt(once,target:target,testUID:uid,compiled:script,
                             approvedDigest:hash,authorizedSample:sample)
    }
}

@MainActor private func nativeAttempt(_ attempt: Attempt, target: Binding, testUID: uid_t,
                              compiled: URL, approvedDigest: Data,
                              authorizedSample: () -> Sample?) -> Outcome {
    func current() -> Sample? {
        guard let app = NSWorkspace.shared.frontmostApplication,
              app.bundleIdentifier == "com.apple.finder", app.processIdentifier == target.pid,
              let s = authorizedSample(), s.binding == target, target.valid(),
              s.emptyA ? s.row == nil : s.singleVisibleA,
              NSWorkspace.shared.frontmostApplication?.processIdentifier == target.pid
        else { return nil }
        return s
    }
    // L06 is never allowed in the original console session or as root.
    guard testUID > 501, getuid() == testUID, geteuid() == testUID,
          compiled.isFileURL, let scriptID = Identity(compiled),
          let bytes = try? Data(contentsOf: compiled),
          Data(SHA256.hash(data: bytes)) == approvedDigest else { return .stopped }
    return attempt.run(target, sample: current, dispatch: {
        guard reserve(target), current()?.emptyA == true else {return false}
        NSWorkspace.shared.activateFileViewerSelecting([$0])
        return true
    }, receipt: { b in
        guard let row = current()?.row, row.matches(b),
              Identity(compiled) == scriptID,
              let verified = try? Data(contentsOf: compiled),
              Data(SHA256.hash(data: verified)) == approvedDigest else { return false }
        let child = Process(), pipe = Pipe()
        child.executableURL = URL(fileURLWithPath:"/usr/bin/osascript")
        child.arguments = ["-l", "JavaScript", compiled.path,
            String(b.windowA), String(b.windowB), String(row.window),
            URL(fileURLWithPath:b.folderA.path,isDirectory:true).absoluteString,
            URL(fileURLWithPath:row.folder.path,isDirectory:true).absoluteString,
            URL(fileURLWithPath:b.fileA.path).absoluteString,
            URL(fileURLWithPath:row.file.path).absoluteString,
            String(b.fileA.dev), String(b.fileA.ino), String(b.fileB.dev), String(b.fileB.ino)]
        child.standardOutput = pipe
        child.standardError = FileHandle.nullDevice
        do { try child.run() } catch { return false }
        let end = ProcessInfo.processInfo.systemUptime + 3
        while child.isRunning && ProcessInfo.processInfo.systemUptime < end {
            Thread.sleep(forTimeInterval: 0.02)
        }
        if child.isRunning { child.terminate(); return false }
        return child.terminationStatus == 0
            && pipe.fileHandleForReading.readDataToEndOfFile() == Data("match|\(b.windowA)|\(b.fileA.dev)|\(b.fileA.ino)\n".utf8)
    })
}

