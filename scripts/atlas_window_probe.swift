// See docs/SEARCH-WINDOWS.md. Build with the KiraBridge Window Service sources.
// Only the probe's nonactivating panel is queried. JSON goes to stdout after teardown.
import AppKit

typealias Row = [String: Any]
struct ProbeFailure: Error { let message: String; init(_ s: String) { message = s } }

final class ProbePanel: NSPanel {
    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }
}

func ownWindow(_ id: CGWindowID) throws -> Row? {
    guard id != kCGNullWindowID,
          let rows = CGWindowListCopyWindowInfo(.optionIncludingWindow, id) as? [Row] else {
        throw ProbeFailure("Window Server unavailable")
    }
    guard let row = rows.first else { return nil }
    guard rows.count == 1, (row[kCGWindowNumber as String] as? NSNumber)?.uint32Value == id,
          (row[kCGWindowOwnerPID as String] as? NSNumber)?.int32Value == getpid() else {
        throw ProbeFailure("Window identity changed")
    }
    return row
}

@MainActor func frames(_ screen: NSScreen) -> [CGRect] {
    let area = screen.visibleFrame.insetBy(dx: 12, dy: 12)
    guard area.width >= 400, area.height >= 240 else { return [] }
    func frame(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat) -> CGRect {
        let left = (area.minX + x * (area.width - w)).rounded()
        let bottom = (area.minY + y * (area.height - h)).rounded()
        return CGRect(x: left, y: bottom, width: w, height: h)
    }
    return [frame(0.08, 0.21, 240, 128), frame(0.75, 0.77, 240, 128),
            frame(0.52, 0.38, 322, 184), frame(0.22, 0.82, 388, 232)]
}

@MainActor func measure(_ targets: [CGRect], id: inout CGWindowID) throws -> [Row] {
    guard let first = targets.first else { throw ProbeFailure("No usable display") }
    let panel = ProbePanel(contentRect: first, styleMask: [.borderless, .nonactivatingPanel],
                           backing: .buffered, defer: false)
    panel.isReleasedWhenClosed = false
    panel.isRestorable = false
    panel.ignoresMouseEvents = true
    panel.hidesOnDeactivate = false
    panel.hasShadow = false
    panel.animationBehavior = .none
    panel.tabbingMode = .disallowed
    defer { panel.orderOut(nil); panel.close() }
    guard let content = panel.contentView else { throw ProbeFailure("No content view") }
    let button = NSButton(frame: CGRect(x: first.width - 112, y: 14, width: 96, height: 32))
    button.title = "Atlas"
    button.autoresizingMask = [.minXMargin, .maxYMargin]
    content.addSubview(button)
    panel.orderFrontRegardless()
    guard let number = CGWindowID(exactly: panel.windowNumber), number != kCGNullWindowID else {
        throw ProbeFailure("No window identity")
    }
    id = number
    return try targets.map { target in
        panel.setFrame(target, display: true, animate: false)
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.045))
        guard !NSApp.isActive, !panel.isKeyWindow, !panel.isMainWindow else {
            throw ProbeFailure("Unexpected activation")
        }
        guard panel.frame == target, let info = try ownWindow(number),
              info[kCGWindowIsOnscreen as String] as? Bool == true,
              let window = try SystemBridge.windowRows([info], titles: false).first,
              window["bounds"] is Row else {
            throw ProbeFailure("Panel not visible at requested frame")
        }
        // Relative geometry comes from the right/bottom layout contract, in points.
        // Independently ask the actual button where AppKit placed its center.
        let w = target.width, h = target.height
        let relative: [CGFloat] = [(w - 112) / w, (h - 46) / h, 96 / w, 32 / h]
        let rect = panel.convertToScreen(button.convert(button.bounds, to: nil))
        let center = [rect.midX, CGDisplayBounds(CGMainDisplayID()).height - rect.midY]
        return ["truncated": false, "windows": [window], "displays": try SystemBridge.displays(), "relative": relative,
                "expected_center": center, "backing_scale": panel.backingScaleFactor]
    }
}

@MainActor func run() throws -> Row {
    guard NSApplication.shared.setActivationPolicy(.accessory), !NSApp.isActive else {
        throw ProbeFailure("Need inactive accessory process")
    }
    let targets = NSScreen.screens.flatMap(frames)
    var id = kCGNullWindowID
    let samples = try autoreleasepool { try measure(targets, id: &id) }
    for _ in 0..<20 {
        RunLoop.current.run(until: Date(timeIntervalSinceNow: 0.025))
        if try ownWindow(id) == nil {
            return ["samples": samples, "window_absent_after_close": true]
        }
    }
    throw ProbeFailure("Window Server still lists the panel")
}

@main struct Probe {
    @MainActor static func main() {
        do {
            let result = try run()
            let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys, .prettyPrinted])
            FileHandle.standardOutput.write(data + Data([10]))
        } catch {
            FileHandle.standardError.write(Data("Atlas probe failed: \(error)\n".utf8))
            exit(1)
        }
    }
}
