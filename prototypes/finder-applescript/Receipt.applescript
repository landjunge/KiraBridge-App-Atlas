on run argv
    if (count argv) is not 3 then return "stop"
    set wantedID to item 1 of argv as integer
    set wantedFolder to item 2 of argv
    set wantedFile to item 3 of argv
    if application id "com.apple.finder" is not running then return "stop"
    try
        with timeout of 2 seconds
            tell application id "com.apple.finder"
                if not frontmost then return "stop"
                if (count of Finder windows) is not 2 then return "stop"
                if (id of front window) is not wantedID then return "stop"
                considering case
                    if (URL of target of front Finder window) is not wantedFolder then return "stop"
                    set marked to selection
                    if (count marked) is not 1 then return "stop"
                    set chosen to item 1 of marked
                    if class of chosen is alias file then return "stop"
                    if (URL of chosen) is not wantedFile then return "stop"
                    if (id of front window) is not wantedID then return "stop"
                    if (URL of target of front Finder window) is not wantedFolder then return "stop"
                end considering
                if not frontmost then return "stop"
                if (id of front window) is not wantedID then return "stop"
                return "match"
            end tell
        end timeout
    on error
        return "stop"
    end try
end run
