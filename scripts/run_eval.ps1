# scripts/run_eval.ps1
#
# Runs eval_model5.py and restarts it automatically if it crashes.
# Each restart continues where the last one stopped (prediction cache),
# so no work is lost. Stops when the run finishes or after MaxRetries.
#
# Start it detached so it keeps running if the terminal/app closes:
#   Start-Process powershell -WindowStyle Hidden -ArgumentList '-ExecutionPolicy Bypass -File scripts\run_eval.ps1 -ImgSz 960'

param(
    [int]$ImgSz = 640,
    [switch]$Sahi,
    [string]$Device = "cpu",
    [int]$Batch = 8,
    [int]$MaxRetries = 20,
    [string]$Python = "$env:USERPROFILE\anaconda3\envs\ml310\python.exe",
    [string]$DataRoot = "$env:USERPROFILE\Desktop\MAI24\Examensarbete - Objektdetektering av personlig skyddsutrustning i industriella miljöer med YOLO\data\processed5"
)

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$OutDir = Join-Path $ScriptDir "..\results\eval_model5"
if ($ImgSz -ne 640) { $OutDir = "${OutDir}_$ImgSz" }
if ($Sahi) { $OutDir = "${OutDir}_sahi" }
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "run.log"

$env:KMP_DUPLICATE_LIB_OK = "TRUE"   # conda OpenMP clash, otherwise tracking aborts
$env:PYTHONIOENCODING = "utf-8"

$PyArgs = @("-u", "eval_model5.py", "--data-root", "`"$DataRoot`"", "--device", $Device,
            "--imgsz", $ImgSz, "--batch", $Batch)
if ($Sahi) { $PyArgs += "--sahi" }

for ($try = 1; $try -le $MaxRetries; $try++) {
    Add-Content $Log "=== start $try  $(Get-Date -Format s)"
    $p = Start-Process -FilePath $Python -WorkingDirectory $ScriptDir -NoNewWindow -Wait -PassThru `
        -ArgumentList $PyArgs `
        -RedirectStandardOutput "$OutDir\stdout.log" -RedirectStandardError "$OutDir\stderr.log"
    Add-Content $Log "=== exit $($p.ExitCode)  $(Get-Date -Format s)"
    if ($p.ExitCode -eq 0) { Add-Content $Log "=== DONE"; exit 0 }
    Start-Sleep -Seconds 10
}
Add-Content $Log "=== GAVE UP after $MaxRetries tries"
exit 1
