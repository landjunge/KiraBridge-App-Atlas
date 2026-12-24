"""Text and file inspection tools. Their results come from standard output only.

Not registered: strings (an Xcode shim that starts the developer tool) and sqlite3 (its
commands run programs). Not offered as switches: sort -o, -T and --compress-program, tail -f
and -F, grep -f and -r, xmllint --c14n (reads the files that external entities name), --noent,
--loaddtd, --output and --shell. uniq writes to a second file operand, so a card must give
it one input only.
"""

TOOLS = {
    "macos": {
        "cksum": "/usr/bin/cksum",
        "cmp": "/usr/bin/cmp",
        "comm": "/usr/bin/comm",
        "cut": "/usr/bin/cut",
        "du": "/usr/bin/du",
        "grep": "/usr/bin/grep",
        "head": "/usr/bin/head",
        "join": "/usr/bin/join",
        "paste": "/usr/bin/paste",
        "sort": "/usr/bin/sort",
        "tail": "/usr/bin/tail",
        "uniq": "/usr/bin/uniq",
        "wc": "/usr/bin/wc",
        "xmllint": "/usr/bin/xmllint",
    }
}
