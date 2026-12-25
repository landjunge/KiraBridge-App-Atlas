import AppKit
import ApplicationServices
// ax <bundle> : prints one line per element: depth|role|identifier|title|value|description|selected|size
let bundle = CommandLine.arguments[1]
guard let app = NSRunningApplication.runningApplications(withBundleIdentifier: bundle).first else { exit(2) }
func get(_ e: AXUIElement, _ a: String) -> CFTypeRef? {
    var v: CFTypeRef?; return AXUIElementCopyAttributeValue(e, a as CFString, &v) == .success ? v : nil
}
var count = 0
func walk(_ e: AXUIElement, _ d: Int) {
    if d > 12 || count > 600 { return }
    count += 1
    let f = ["AXRole", "AXIdentifier", "AXTitle", "AXValue", "AXDescription", "AXSelected"].map { a -> String in
        if let v = get(e, a) { if let s = v as? String { return s }; if let n = v as? NSNumber { return n.stringValue } }
        return ""
    }
    var size = CGSize.zero
    if let v = get(e, "AXSize") { AXValueGetValue(v as! AXValue, .cgSize, &size) }
    print("\(d)|" + f.joined(separator: "|") + "|\(Int(size.width))x\(Int(size.height))")
    for c in (get(e, "AXChildren") as? [AXUIElement]) ?? [] { walk(c, d + 1) }
}
for w in (get(AXUIElementCreateApplication(app.processIdentifier), "AXWindows") as? [AXUIElement]) ?? [] { walk(w, 0) }
