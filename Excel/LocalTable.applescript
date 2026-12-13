-- Excel passes only a source mode and a cell address. The image stays in the native app.
on readTable(request)
    try
        set divider to offset of "|" in request
        if divider < 2 then return "ERROR|Invalid LocalTable request."
        set inputMode to text 1 thru (divider - 1) of request
        if inputMode is not "clipboard" and inputMode is not "file" then return "ERROR|Invalid source."
        set targetCell to text (divider + 1) thru -1 of request
        set helperPath to (POSIX path of (path to home folder)) & "Applications/LocalTable.app/Contents/MacOS/LocalTable"
        with timeout of 3600 seconds
            set resultText to do shell script (quoted form of helperPath & " --excel " & quoted form of inputMode & " " & quoted form of targetCell) without altering line endings
        end timeout
        if resultText is "" then return "CANCEL"
        return resultText
    on error errText number errNum
        if errNum = -128 then return "CANCEL"
        return "ERROR|Could not start LocalTable. Check ~/Applications/LocalTable.app. " & errText
    end try
end readTable
