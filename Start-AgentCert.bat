@echo off
setlocal
title AgentCert
pushd "%~dp0" || goto failed
set "PATH=%LocalAppData%\Programs\Python\Python311;%ProgramFiles%\dotnet;%PATH%"
python -m course_demo.launch
if errorlevel 1 goto failed
popd
exit /b 0
:failed
echo Please run Install-AgentCert.bat first or check the error above.
pause
exit /b 1
