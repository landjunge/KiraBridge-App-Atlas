"""Command line companions of Apple apps that need no window. Results come from standard output
or a named output file.

A package of its own, like tools/inspect: adding tools elsewhere would void older evidence.
Not offered: pkgutil --forget/--learn, sips and mdls writes, aa extract.
"""

from ...flags import FLAGS, STRICT

TOOLS = {
    "macos": {
        "aa": "/usr/bin/aa",
        "compression_tool": "/usr/bin/compression_tool",
        "cupsfilter": "/usr/sbin/cupsfilter",
        "dscacheutil": "/usr/bin/dscacheutil",
        "mdls": "/usr/bin/mdls",
        "pkgutil": "/usr/sbin/pkgutil",
        "ps": "/bin/ps",
        "simctl": "/Applications/Xcode.app/Contents/Developer/usr/bin/simctl",
        "system_profiler": "/usr/sbin/system_profiler",
        "vm_stat": "/usr/bin/vm_stat",
        "xar": "/usr/bin/xar",
    }
}

FLAGS.update({
    "aa": {"-a", "-d", "-i", "-o"},
    "compression_tool": {"-a", "-decode", "-encode", "-i", "-o"},
    "cupsfilter": set(),
    "dscacheutil": {"-a", "-q"},
    "mdls": {"-name", "-raw"},
    "pkgutil": {"--payload-files", "--pkg-info-plist", "--pkgs"},
    "ps": {"-A", "-o", "-p"},
    "simctl": {"-j"},
    "system_profiler": {"-json"},
    "vm_stat": {"-c"},
    "xar": {"-f", "-t", "-tf"},
})
STRICT.update(TOOLS["macos"])
