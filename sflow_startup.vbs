' SFlow - Silent auto-start wrapper
' Runs the batch file without showing any console window

Set objShell = CreateObject("WScript.Shell")
objShell.Run """D:\saas\sflow\sflow\sflow_start.bat""", 0, False
Set objShell = Nothing
