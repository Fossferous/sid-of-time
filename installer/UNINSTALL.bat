@echo off
title Uninstall SID of Time
powershell -NoProfile -ExecutionPolicy Bypass -Command "Remove-Item -Recurse -Force \"$env:LOCALAPPDATA\SID of Time\" -ErrorAction SilentlyContinue; Remove-Item \"$([Environment]::GetFolderPath('Desktop'))\SID of Time.lnk\",\"$([Environment]::GetFolderPath('Programs'))\SID of Time.lnk\" -ErrorAction SilentlyContinue; Write-Host 'SID of Time has been removed.'"
pause
