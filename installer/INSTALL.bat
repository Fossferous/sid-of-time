@echo off
title Install SID of Time
cd /d "%~dp0"
if not exist "SID_of_Time_C64_OST.exe" (
  echo Could not find SID_of_Time_C64_OST.exe next to this installer.
  echo Please extract the whole zip first ^(right-click -^> Extract All^).
  pause
  exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
echo.
pause
