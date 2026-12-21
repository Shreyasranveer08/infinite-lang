@echo off
setlocal
echo ============================================
echo   Infinite Language v2.0.0 - Installer (CMD)
echo ============================================
echo.

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

set "ROOT=%~dp0"
if "%ROOT:~-1%"=="\" set "ROOT=%ROOT:~0,-1%"
set "BIN=%ROOT%\bin"

echo [1/2] Installing Infinite package with pip...
python -m pip install --no-build-isolation -e "%ROOT%" >nul 2>&1
if errorlevel 1 (
    echo [INFO] pip editable install skipped; using built-in bin\infinite.cmd wrapper.
) else (
    echo [OK] Installed via pip!
)

echo [2/2] Adding "%BIN%" to your User PATH...
powershell -NoProfile -Command "$p = [Environment]::GetEnvironmentVariable('Path', 'User'); if ($p -notlike '*%BIN%*') { [Environment]::SetEnvironmentVariable('Path', ($p.TrimEnd(';') + ';%BIN%'), 'User'); Write-Host '[OK] Added to User PATH!' } else { Write-Host '[OK] Already in User PATH!' }"

echo.
echo ============================================
echo   SUCCESS! Close and reopen CMD / PowerShell
echo   Then type anywhere:
echo     infinite --version
echo     infinite --playground
echo     infinite examples\easy_syntax.inf
echo ============================================
pause
