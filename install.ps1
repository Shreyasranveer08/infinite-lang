# Infinite Language v2.0.0 - PowerShell Installer
$ErrorActionPreference = "Stop"

Write-Host "============================================" -ForegroundColor Cyan
Write-Host "  Infinite Language v2.0.0 - Installer" -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Python 3.10+ not found in PATH." -ForegroundColor Red
    exit 1
}

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Bin = Join-Path $Root "bin"

Write-Host "[1/2] Installing Infinite package via pip..." -ForegroundColor Yellow
try {
    python -m pip install --no-build-isolation -e $Root | Out-Null
    Write-Host "[OK] Installed via pip!" -ForegroundColor Green
} catch {
    Write-Host "[INFO] pip install skipped; using bin\infinite.cmd wrapper." -ForegroundColor DarkYellow
}

Write-Host "[2/2] Ensuring $Bin is in User PATH..." -ForegroundColor Yellow
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if (-not $userPath) { $userPath = "" }
if ($userPath.Split(";") -notcontains $Bin) {
    $newPath = ($userPath.TrimEnd(";") + ";" + $Bin).TrimStart(";")
    [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
    Write-Host "[OK] Added $Bin to User PATH!" -ForegroundColor Green
} else {
    Write-Host "[OK] Already in User PATH!" -ForegroundColor Green
}

Write-Host ""
Write-Host "SUCCESS! Open a new CMD / PowerShell / VS Code terminal and run:" -ForegroundColor Green
Write-Host "  infinite --version"
Write-Host "  infinite --playground"
Write-Host "  infinite examples/easy_syntax.inf"
