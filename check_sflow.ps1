Get-WmiObject Win32_Process | Where-Object {
    ($_.Name -eq 'python.exe' -or $_.Name -eq 'pythonw.exe') -and
    $_.CommandLine -like '*main.py*'
} | Select-Object ProcessId, Name | Format-Table
