# deployment/windows/install.ps1
#
# Installs SafetyVision on a Windows computer (run once, from the repo):
#   powershell -ExecutionPolicy Bypass -File deployment\windows\install.ps1
#
# Steps:
#   1. Python environment backend\.venv with all packages (GPU version of
#      PyTorch if an NVIDIA card is found). -Python uses an existing one.
#   2. backend\.env with a new secret key (never overwritten)
#   3. Builds the web app (needs Node.js) into frontend\dist
#   4. HTTPS certificate for this computer (backend\certs)
#   5. First admin user, if there is none
# Then: start.ps1 starts it, autostart.ps1 makes it start with Windows.
#
# Options: -Python <python.exe>  -SkipPackages  -SkipFrontend  -NoHttps

param(
    [string]$Python = "",
    [switch]$SkipPackages,
    [switch]$SkipFrontend,
    [switch]$NoHttps
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$Helper = Join-Path $PSScriptRoot "setup_helper.py"

function Step($text) { Write-Host ""; Write-Host "== $text" -ForegroundColor Cyan }
function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what misslyckades (kod $LASTEXITCODE)" } }

# 1. Python
Step "1/5 Python-miljö"
if (-not $Python) {
    $Venv = Join-Path $Backend ".venv"
    $Python = Join-Path $Venv "Scripts\python.exe"
    if (-not (Test-Path $Python)) {
        $base = (Get-Command py -ErrorAction SilentlyContinue)
        if ($base) { & py -3 -m venv $Venv } else { & python -m venv $Venv }
        Check "Skapa Python-miljö (installera Python 3.10+ från python.org)"
    }
}
Write-Host "Python: $Python"
if (-not $SkipPackages) {
    & $Python -m pip install --upgrade pip; Check "pip"
    if (Get-Command nvidia-smi -ErrorAction SilentlyContinue) {
        Write-Host "NVIDIA-grafikkort hittat: installerar GPU-versionen av PyTorch"
        & $Python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
        Check "PyTorch (GPU)"
    }
    & $Python -m pip install -r (Join-Path $Backend "requirements-ml.txt"); Check "Paket"
}

# 2. Settings / secret key
Step "2/5 Inställningar (backend\.env)"
& $Python $Helper env $Backend; Check ".env"

# 3. Web app
Step "3/5 Webbappen"
if (-not $SkipFrontend) {
    if (-not (Get-Command npm -ErrorAction SilentlyContinue)) { throw "Node.js saknas: installera från nodejs.org" }
    Push-Location $Frontend
    try {
        # install (not ci): ci deletes node_modules first and fails if a file is in use
        & npm install --no-audit --no-fund; Check "npm install"
        & npm run build; Check "npm run build"
    } finally { Pop-Location }
} else { Write-Host "Hoppar över (-SkipFrontend)" }

# 4. HTTPS
Step "4/5 HTTPS-certifikat"
if (-not $NoHttps) { & $Python $Helper cert $Backend $env:COMPUTERNAME; Check "Certifikat" }
else { Write-Host "Hoppar över (-NoHttps): appen körs på http" }

# 5. First admin
Step "5/5 Administratör"
$users = (& $Python $Helper users $Backend | Select-Object -Last 1)
Check "Läsa användare"
if ([int]$users -eq 0) {
    $email = Read-Host "E-post för första admin"
    $name = Read-Host "Namn"
    Push-Location $Backend
    try { & $Python create_user.py $email $name admin; Check "Skapa admin" } finally { Pop-Location }
} else { Write-Host "$users användare finns redan" }

Write-Host ""
Write-Host "Klart. Starta med:  powershell -ExecutionPolicy Bypass -File `"$PSScriptRoot\start.ps1`"" -ForegroundColor Green
Write-Host "Starta med Windows:  (som administratör) ...\autostart.ps1"
