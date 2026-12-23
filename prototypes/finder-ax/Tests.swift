import Foundation
import Darwin
@main struct Tests {
    @MainActor static func main() throws {
        let root = URL(fileURLWithPath:CommandLine.arguments[1],isDirectory:true)
        func identity(_ path:String, _ folder:Bool=false) -> Identity {
            Identity(root.appendingPathComponent(path),folder:folder)!
        }
        let a=identity("A",true),b=identity("B",true)
        let x=identity("A/Probe-47.txt"),y=identity("B/Probe-47.txt")
        func bind(_ pid:Int32=32,_ win:Int=71,_ folder: Identity?=nil,_ tab:String="A") -> Binding {
            Binding(pid:pid,windowA:win,windowB:72,tabA:tab,tabB:"B",generation:0,
                    folderA:folder ?? a,folderB:b,fileA:x,fileB:y)
        }
        let t=bind()
        precondition(t.valid())
        for test in ["pid","window","folder","tab","focus","ABA","lost","post","badReceipt","ok"] {
            let epoch=Epoch(); epoch.pulse(); epoch.ready()
            var calls=0, reads=0, samples=0
            let attempt=Attempt()
            func sample() -> Sample? {
                samples += 1
                var observed=t
                if samples == 2 {
                    switch test {
                    case "pid": observed=bind(33)
                    case "window": observed=bind(32,72)
                    case "folder": observed=bind(32,71,b)
                    case "tab": observed=bind(32,71,a,"other")
                    case "focus": epoch.invalidate()
                    case "ABA":
                        let signal = DispatchSemaphore(value:0)
                        Thread.detachNewThread { epoch.invalidate(); epoch.invalidate(); signal.signal() }
                        precondition(signal.wait(timeout:.now()+1) == .success)
                    case "lost": epoch.close()
                    default: break
                    }
                }
                guard epoch.matches(t.generation) else {return nil}
                return Sample(binding:observed,emptyA:calls==0,row:calls==0 ? nil :
                    BoundRow(window:71,folder:a,file:x))
            }
            @MainActor func run() -> Outcome {
                attempt.run(t,sample:sample,dispatch:{ url in
                    precondition(url.path==x.path); calls+=1
                    if test=="post" {epoch.invalidate()}
                    return true
                },receipt:{_ in reads+=1; return test != "badReceipt"})
            }
            let result=run()
            let expected: Outcome = test=="ok" ? .confirmed : (["post","badReceipt"].contains(test) ? .open : .stopped)
            precondition(result==expected && calls==(expected == .stopped ? 0 : 1))
            precondition(run() == .stopped && calls <= 1)
            print(test,result,"dispatch",calls,"receipt",reads)
        }
        precondition(reserve(t) && !reserve(t))
        print("exclusive marker: second reservation stopped")
    }
}
