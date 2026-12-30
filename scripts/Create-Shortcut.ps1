$ErrorActionPreference = 'Stop'
$packageDir = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $packageDir 'PoE2VietHoa.exe'
if (-not (Test-Path $exe)) {
  throw "Missing $exe"
}

$desktop = [Environment]::GetFolderPath('Desktop')
$wsh = New-Object -ComObject WScript.Shell

$main = Join-Path $desktop 'Path of Exile 2 (Viet Hoa).lnk'
$s1 = $wsh.CreateShortcut($main)
$s1.TargetPath = $exe
$s1.WorkingDirectory = $packageDir
$s1.Description = 'KHUYEN DUNG: mo game + overlay mot lan bam'
$s1.Save()

$attach = Join-Path $desktop '2 - Viet Hoa chi overlay (mo SAU khi game chay).lnk'
$oldAttach = Join-Path $desktop 'Path of Exile 2 (Viet Hoa - chi overlay).lnk'
if (Test-Path $oldAttach) { Remove-Item -Force $oldAttach }
$s2 = $wsh.CreateShortcut($attach)
$s2.TargetPath = $exe
$s2.Arguments = '--no-launch-game'
$s2.WorkingDirectory = $packageDir
$s2.Description = 'Chi overlay; tu mo game bang x64/Steam truoc'
$s2.Save()

Write-Host "Shortcut: $main"
Write-Host "Shortcut: $attach"