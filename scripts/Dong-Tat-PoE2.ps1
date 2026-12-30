# Đóng process PoE2 để launcher GGG patch được PathOfExile.exe
$ErrorActionPreference = 'SilentlyContinue'
$names = @('PoE2VietHoa', 'PathOfExile_x64', 'PathOfExile')
foreach ($n in $names) {
  Get-Process -Name $n | Stop-Process -Force
}
$gameDir = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$tmp = Join-Path $gameDir 'PathOfExile.tmp'
if (Test-Path $tmp) {
  Remove-Item -Force $tmp
  Write-Host "Da xoa PathOfExile.tmp"
}
Write-Host "Da dong PoE2 / Viet Hoa. Mo lai shortcut Path of Exile 2 (Viet Hoa)."
pause