@echo off
rem Copies the EVO plugin into the game. Double-click this file, or see update-plugin.ps1.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0update-plugin.ps1" %*
set result=%errorlevel%
pause
exit /b %result%
