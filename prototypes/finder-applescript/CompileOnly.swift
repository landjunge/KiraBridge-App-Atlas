import Foundation
let source = try String(contentsOfFile: "Receipt.applescript", encoding: .utf8)
guard let script = NSAppleScript(source: source) else { exit(2) }
var error: NSDictionary?
guard script.compileAndReturnError(&error) else {
    print(error?["NSAppleScriptErrorNumber"] ?? "compile failed")
    print(error?["NSAppleScriptErrorBriefMessage"] ?? "no detail")
    print(error?["NSAppleScriptErrorRange"] ?? "unknown range")
    exit(3)
}
print("compiled only")
