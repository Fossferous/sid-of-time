$ErrorActionPreference = "Stop"
$src = Join-Path $PSScriptRoot "SID_of_Time_C64_OST.exe"
$dir = Join-Path $env:LOCALAPPDATA "SID of Time"
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item $src (Join-Path $dir "SID_of_Time_C64_OST.exe") -Force
$exe = Join-Path $dir "SID_of_Time_C64_OST.exe"
$ws = New-Object -ComObject WScript.Shell
$targets = @(
  (Join-Path ([Environment]::GetFolderPath("Desktop")) "SID of Time.lnk"),
  (Join-Path ([Environment]::GetFolderPath("Programs")) "SID of Time.lnk")
)
foreach ($t in $targets) {
  $s = $ws.CreateShortcut($t)
  $s.TargetPath = $exe
  $s.WorkingDirectory = $dir
  $s.IconLocation = "$exe,0"
  $s.Description = "Ocarina of Time on the Commodore 64"
  $s.Save()
}
Write-Host "Installed! Look for 'SID of Time' on your Desktop and in the Start Menu." -ForegroundColor Green
