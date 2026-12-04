# deployment/windows/autostart.ps1
#
# Makes SafetyVision start by itself when the computer starts, also when
# nobody logs in (Windows Task Scheduler). Run as administrator:
#   powershell -ExecutionPolicy Bypass -File deployment\windows\autostart.ps1
# Remove again:
#   ... autostart.ps1 -Remove
#
# Options passed on to start.ps1: -Port 8443 -Python <python.exe>

param(
    [switch]$Remove,
    [int]$Port = 8443,
    [string]$Python = ""
)

$ErrorActionPreference = "Stop"
$TaskName = "SafetyVision"

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
         ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { throw "Kör PowerShell som administratör." }

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Autostart borttagen."
    return
}

$Start = Join-Path $PSScriptRoot "start.ps1"
$arg = "-NoProfile -ExecutionPolicy Bypass -File `"$Start`" -Port $Port"
if ($Python) { $arg += " -Python `"$Python`"" }

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arg
$trigger = New-ScheduledTaskTrigger -AtStartup
# SYSTEM: runs without anyone logged in. Restarted by Windows if it fails.
$principal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1)

Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger -Principal $principal `
    -Settings $settings -Force | Out-Null

# Let other computers in the network reach the app
if (-not (Get-NetFirewallRule -DisplayName $TaskName -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName $TaskName -Direction Inbound -Protocol TCP -LocalPort $Port `
        -Action Allow -Profile Domain,Private | Out-Null
}

Write-Host "Klart: SafetyVision startar nu automatiskt med datorn (port $Port)."
Write-Host "Starta direkt utan omstart:  Start-ScheduledTask -TaskName $TaskName"
