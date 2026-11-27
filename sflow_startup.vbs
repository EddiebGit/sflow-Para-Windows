' SFlow - Silent auto-start wrapper
' Runs the batch file without showing any console window

Set objShell = CreateObject("WScript.Shell")
strPath = WScript.ScriptFullName
Set objFSO = CreateObject("Scripting.FileSystemObject")
strFolder = objFSO.GetParentFolderName(strPath)
objShell.Run """" & strFolder & "\sflow_start.bat""", 0, False
Set objShell = Nothing
