import AppKit
import Darwin
import CryptoKit

struct Identity: Equatable {
    let path: String
    let dev: dev_t
    let ino: ino_t
    init?(_ url: URL, folder: Bool = false) {
        var s = stat()
        guard url.isFileURL, url.path == url.resolvingSymlinksInPath().path,
              lstat(url.path, &s) == 0,
              s.st_mode & S_IFMT == (folder ? S_IFDIR : S_IFREG),
              folder || s.st_nlink == 1 else { return nil }
        path = url.path; dev = s.st_dev; ino = s.st_ino
    }
}
struct Binding: Equatable {
    let pid: pid_t
    let windowA, windowB: Int
    let tabA, tabB: String
    let generation: UInt64
    let folderA, folderB, fileA, fileB: Identity
    func valid() -> Bool {
        guard pid > 0, windowA > 0, windowB > 0, windowA != windowB,
              !tabA.isEmpty, !tabB.isEmpty, folderA.path.hasSuffix("/A"),
              folderB.path == String(folderA.path.dropLast()) + "B",
              fileA.path == folderA.path + "/Probe-47.txt",
              fileB.path == folderB.path + "/Probe-47.txt",
              fileA.dev == fileB.dev, fileA.ino != fileB.ino else { return false }
        return [folderA,folderB].allSatisfy { Identity(URL(fileURLWithPath:$0.path),folder:true) == $0 }
            && [fileA,fileB].allSatisfy { Identity(URL(fileURLWithPath:$0.path)) == $0 }
    }
}
// The isolated host must supply a fresh fail-closed AX and permission check.
// Return nil on any other focus, unknown target, dialog, changed B or missing grant.
struct Sample {
    let binding: Binding
    let emptyA: Bool
    // Derived only from the bound AX row, never from the requested URL.
    let row: BoundRow?
    var singleVisibleA: Bool { row?.matches(binding) == true }
}
struct BoundRow {
    let window: Int
    let folder, file: Identity
    func matches(_ b: Binding) -> Bool {
        window == b.windowA && folder == b.folderA && file == b.fileA
    }
}
enum Outcome: Equatable { case stopped, open, confirmed }
final class Attempt {
    private var consumed = false
    @MainActor func run(_ target: Binding, sample: () -> Sample?,
                        dispatch: (URL) -> Void, receipt: (Binding) -> Bool,
                        now: () -> Double = { ProcessInfo.processInfo.systemUptime }) -> Outcome {
        guard !consumed else { return .stopped }
        consumed = true
        func checked() -> Sample? {
            guard let s = sample(), s.binding == target, target.valid() else { return nil }
            return s
        }
        guard checked()?.emptyA == true else { return .stopped }
        let start = now()
        guard checked()?.emptyA == true else { return .stopped }
        dispatch(URL(fileURLWithPath:target.fileA.path))
        guard checked() != nil, now() - start < 5, receipt(target),
              checked()?.singleVisibleA == true, now() - start < 5 else { return .open }
        return .confirmed
    }
}
#if !MODEL
@MainActor func nativeAttempt(_ attempt: Attempt, target: Binding, testUID: uid_t,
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
        NSWorkspace.shared.activateFileViewerSelecting([$0])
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
#endif
