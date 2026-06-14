# run_app.ps1
# Activates the project's virtualenv (if present), starts app.py in a separate process,
# waits until the server is reachable, and opens the default browser to the app URL.
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$venvActivate = Join-Path $scriptDir ".venv\Scripts\Activate.ps1"

# Determine python executables (prefer venv). Prefer pythonw (no console) if available so server runs without a visible console window.
$pythonExe = "python"
$pythonwExe = $null
$venvPython = Join-Path $scriptDir ".venv\Scripts\python.exe"
$venvPythonw = Join-Path $scriptDir ".venv\Scripts\pythonw.exe"
if (Test-Path $venvPythonw) {
    $pythonwExe = $venvPythonw
    $pythonExe = $venvPython
} elseif (Test-Path $venvPython) {
    $pythonExe = $venvPython
} elseif (Test-Path $venvActivate) {
    # activate to prefer venv python
    Write-Host "Activating virtualenv..."
    . $venvActivate
    $pythonExe = "python"
    # try to detect system pythonw
    if (Get-Command pythonw -ErrorAction SilentlyContinue) { $pythonwExe = "pythonw" }
}

$appScript = Join-Path $scriptDir 'run_server.py'
$url = 'http://127.0.0.1:1998'

Write-Host "Starting e-KAS server..."
# Start the server in a new (minimized) process so this script can continue
try {
    # choose executable: pythonw if available (no console), otherwise python
    $exeToRun = $pythonExe
    if ($pythonwExe) { $exeToRun = $pythonwExe }
    # Start without showing console. If pythonw is used it will run without console; if python is used we request Hidden window style
    $proc = Start-Process -FilePath $exeToRun -ArgumentList "`"$appScript`"" -WorkingDirectory $scriptDir -WindowStyle Hidden -PassThru
    Write-Host "Server process started (PID: $($proc.Id)). Waiting for it to become available..."
} catch {
    Write-Warning "Gagal memulai proses server: $_. Exception.Message"
    Write-Host "Falling back to running in current window..."
    & $pythonExe $appScript
    return
}

# Poll the URL until it responds (timeout ~30s)
$ready = $false
$maxAttempts = 30
for ($i=0; $i -lt $maxAttempts; $i++) {
    try {
        $resp = Invoke-WebRequest -Uri $url -UseBasicParsing -Method Head -TimeoutSec 2 -ErrorAction Stop
        if ($resp.StatusCode -ge 200 -and $resp.StatusCode -lt 400) {
            $ready = $true
            break
        }
    } catch {
        # If the process exited during wait, abort early and show message
        if ($proc.HasExited) {
            Write-Warning "Server process exited with code $($proc.ExitCode) while starting. Writing startup errors to logs/startup.log and exiting..."
            # Capture startup output by running once and saving to log
            $logDir = Join-Path $scriptDir 'logs'
            if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
            $logFile = Join-Path $logDir 'startup.log'
            try {
                & $pythonExe $appScript *>&1 | Out-File -FilePath $logFile -Encoding UTF8
                Write-Host "Startup errors written to: $logFile"
            } catch {
                Write-Warning "Failed to write startup log: $_"
            }
            return
        }
    }
    Start-Sleep -Seconds 1
}

if ($ready) {
    Write-Host "Server is up. Opening browser to $url"
    # Try to open in Chrome with a mobile-sized window for a responsive preview, fallback to default browser
    $chromePaths = @(
        "$env:ProgramFiles(x86)\Google\Chrome\Application\chrome.exe",
        "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
        "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
    )
    $chrome = $chromePaths | Where-Object { Test-Path $_ } | Select-Object -First 1
    if ($chrome) {
        # Open two windows: one mobile-sized and one normal for convenience
        $mobileSize = "--new-window --app=$url --window-size=375,812"
        try {
            Start-Process -FilePath $chrome -ArgumentList $mobileSize
            Start-Sleep -Milliseconds 500
        } catch {
            Start-Process $url
        }
    } else {
        Start-Process $url
    }
} else {
    Write-Warning "Server did not respond within timeout. Opening browser anyway."
    Start-Process $url
}

Write-Host "You can close this window; the server runs in a separate process (PID: $($proc.Id))."
# Attempt to close the PowerShell window automatically by terminating this PowerShell process.
# This forces the window to close even if the terminal's close-on-exit setting prevents automatic closing.
Start-Sleep -Milliseconds 500
try {
    Stop-Process -Id $PID -Force
} catch {
    # fallback to normal exit if Stop-Process fails
    exit 0
}
