# deployment/windows/start.ps1
#
# Starts SafetyVision (backend + web app on one address) and restarts it
# automatically if it ever stops. Logs go to backend\logs\.
#
#   powershell -ExecutionPolicy Bypass -File deployment\windows\start.ps1
#   ... -Port 8443 -Python C:\path\to\python.exe
#
# HTTPS is used when backend\certs\cert.pem and key.pem exist (install.ps1
# creates them). Stop with Ctrl+C (or stop the scheduled task).

param(
    [int]$Port = 8443,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Backend = Join-Path $Root "backend"
if (-not $Python) { $Python = Join-Path $Backend ".venv\Scripts\python.exe" }
if (-not (Test-Path $Python)) { throw "Python hittades inte: $Python (kör install.ps1 först)" }

$env:CUDA_MODULE_LOADING = "LAZY"      # see backend/realtime/device.py
$env:KMP_DUPLICATE_LIB_OK = "TRUE"
$env:PYTHONIOENCODING = "utf-8"

$Logs = Join-Path $Backend "logs"
New-Item -ItemType Directory -Force $Logs | Out-Null
# Logs older than 30 days are removed
Get-ChildItem $Logs -Filter "*.log" | Where-Object { $_.LastWriteTime -lt (Get-Date).AddDays(-30) } |
    Remove-Item -Force -ErrorAction SilentlyContinue

$Cert = Join-Path $Backend "certs\cert.pem"
$Key = Join-Path $Backend "certs\key.pem"
$UvicornArgs = @("-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "$Port")
$Scheme = "http"
if ((Test-Path $Cert) -and (Test-Path $Key)) {
    $UvicornArgs += @("--ssl-certfile", "`"$Cert`"", "--ssl-keyfile", "`"$Key`"")
    $Scheme = "https"
}

Write-Host "SafetyVision startar på ${Scheme}://$($env:COMPUTERNAME):$Port  (Ctrl+C stoppar)"
while ($true) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $p = Start-Process -FilePath $Python -ArgumentList $UvicornArgs -WorkingDirectory $Backend `
        -NoNewWindow -PassThru `
        -RedirectStandardOutput (Join-Path $Logs "backend-$stamp.log") `
        -RedirectStandardError (Join-Path $Logs "backend-$stamp.err.log")
    $p.WaitForExit()
    Write-Host "$(Get-Date -Format s) SafetyVision stoppade (kod $($p.ExitCode)), startar om om 5 s..."
    Start-Sleep -Seconds 5
}
