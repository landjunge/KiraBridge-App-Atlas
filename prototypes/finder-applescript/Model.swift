import Foundation
@main struct Model {
    @MainActor static func main() {
        let root = URL(fileURLWithPath:FileManager.default.currentDirectoryPath).appendingPathComponent("tmp")
        let a = root.appendingPathComponent("A"), b = root.appendingPathComponent("B")
        func fixed(_ g: UInt64) -> Binding {
            Binding(pid: 47,windowA: 1,windowB: 2,tabA:"A",tabB:"B",generation:g,
                    folderA:Identity(a,folder:true)!,folderB:Identity(b,folder:true)!,
                    fileA:Identity(a.appendingPathComponent("Probe-47.txt"))!,
                    fileB:Identity(b.appendingPathComponent("Probe-47.txt"))!)
        }
        let target = fixed(0)
        for name in ["wrongWindow","preSwitch","noGrant","stable","postSwitch","ABA","badReceipt","invisible","timeout"] {
            var n = 0, calls = 0, reads = 0
            let attempt = Attempt()
            func sample() -> Sample? {
                n += 1
                if name == "noGrant" || (name == "postSwitch" && n >= 3) { return nil }
                let wrong = name == "wrongWindow" || (name == "preSwitch" && n == 2)
                let other = Binding(pid:47,windowA:2,windowB:1,tabA:"B",tabB:"A",generation:1,
                    folderA:target.folderA,folderB:target.folderB,fileA:target.fileA,fileB:target.fileB)
                return Sample(binding:wrong ? other : (name == "ABA" && n == 4 ? fixed(2) : target),
                              emptyA:calls == 0,singleVisibleA:calls == 1 && name != "invisible")
            }
            let result = attempt.run(target, sample: sample, dispatch: { url in
                precondition(Identity(url) == target.fileA); calls += 1
            }, receipt: { _ in reads += 1; return name != "badReceipt" },
            now: { name == "timeout" && reads > 0 ? 5.01 : 0 })
            let stop = ["wrongWindow","preSwitch","noGrant"].contains(name)
            precondition(calls == (stop ? 0 : 1))
            precondition(result == (stop ? .stopped : name == "stable" ? .confirmed : .open))
            precondition(attempt.run(target,sample:sample,dispatch:{_ in fatalError()},receipt:{_ in fatalError()}) == .stopped)
            print(name,result,calls,reads)
        }
    }
}
