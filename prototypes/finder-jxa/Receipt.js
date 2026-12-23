// No Finder events. The independent AX reader supplies the observed row.
// Inputs: window A, window B, observed window, folder A, observed folder,
// expected URL, observed URL, A device, A inode, B device, B inode.
ObjC.import("Foundation");
function run(v) {
    try {
        if (v.length !== 11) return "stop";
        const [a,b,w,folder,seenFolder,want,seen,dev,ino,devB,inoB] = v;
        if (![a,b,w,dev,ino,devB,inoB].every(x=>/^[1-9][0-9]*$/.test(x)) ||
            a === b || a !== w || folder !== seenFolder ||
            !folder.endsWith("/A/") || want !== folder+"Probe-47.txt" ||
            want !== seen || dev !== devB || ino === inoB) return "stop";
        const url = $.NSURL.URLWithString($(want));
        if (!url.isFileURL || ObjC.unwrap(url.absoluteString) !== want ||
            ObjC.unwrap(url.URLByResolvingSymlinksInPath.path) !== ObjC.unwrap(url.path))
            return "stop";
        const attrs = $.NSFileManager.defaultManager.attributesOfItemAtPathError(url.path,null);
        const attr = k=>ObjC.unwrap(attrs.objectForKey(k).description);
        if (attr("NSFileType") !== "NSFileTypeRegular" || attr("NSFileReferenceCount") !== "1" ||
            attr("NSFileSystemNumber") !== dev || attr("NSFileSystemFileNumber") !== ino)
            return "stop";
        return ["match",w,dev,ino].join("|");
    } catch (_) { return "stop"; }
}
