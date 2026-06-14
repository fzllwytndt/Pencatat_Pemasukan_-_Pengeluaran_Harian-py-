# create_shortcut.ps1
# Creates a desktop shortcut 'e-KAS.lnk' that launches run_app.ps1 in PowerShell
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$WshShell = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'e-KAS.lnk'
$shortcut = $WshShell.CreateShortcut($lnkPath)
$powershellPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$shortcut.TargetPath = $powershellPath
# Arguments: run the run_app.ps1 file and keep the window open
$shortcut.Arguments = "-ExecutionPolicy Bypass -File `"$scriptDir\run_app.ps1`""
$shortcut.WorkingDirectory = $scriptDir
$shortcut.WindowStyle = 1
# Optionally set an icon - using PowerShell's icon by default
$shortcut.Save()
Write-Host "Shortcut created at: $lnkPath"
