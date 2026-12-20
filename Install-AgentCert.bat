@echo off
setlocal
title AgentCert Setup
pushd "%~dp0" || goto failed
set "PATH=%LocalAppData%\Programs\Python\Python311;%ProgramFiles%\dotnet;%PATH%"
python -c "import sys;sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto sdk
echo Installing Python 3.11...
winget install --exact --id Python.Python.3.11 --source winget --scope user --silent --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto failed
:sdk
dotnet --list-sdks 2>nul | findstr /b /l "10." >nul
if not errorlevel 1 goto build
echo Installing .NET 10 SDK...
winget install --exact --id Microsoft.DotNet.SDK.10 --source winget --silent --accept-source-agreements --accept-package-agreements
if errorlevel 1 goto failed
:build
python install.py
if errorlevel 1 goto failed
echo Setup complete.
if /i "%~1"=="--install-only" exit /b 0
call Start-AgentCert.bat
exit /b %errorlevel%
:failed
echo Setup failed. Check the error above and see README.md.
pause
exit /b 1
