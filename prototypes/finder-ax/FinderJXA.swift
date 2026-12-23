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
                        dispatch: (URL) -> Bool, receipt: (Binding) -> Bool,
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
        guard dispatch(URL(fileURLWithPath:target.fileA.path)) else { return .stopped }
        guard checked() != nil, now() - start < 5, receipt(target),
              checked()?.singleVisibleA == true, now() - start < 5 else { return .open }
        return .confirmed
    }
}
// Exclusive marker for this fixture pair survives process restart. Never auto-remove.
func reserve(_ target: Binding) -> Bool {
    let dir = URL(fileURLWithPath:target.folderA.path).deletingLastPathComponent()
    let fd = open(dir.path,O_RDONLY | O_DIRECTORY | O_NOFOLLOW)
    guard fd >= 0 else {return false}
    defer {close(fd)}
    var st = stat()
    guard fstat(fd,&st) == 0, st.st_uid == geteuid(), st.st_mode & 0o077 == 0,
          target.valid() else {return false}
    let token = openat(fd,".finder47-consumed",O_CREAT | O_EXCL | O_WRONLY | O_NOFOLLOW,0o600)
    guard token >= 0 else {return false}
    defer {close(token)}
    return fsync(token) == 0 && fsync(fd) == 0
}
