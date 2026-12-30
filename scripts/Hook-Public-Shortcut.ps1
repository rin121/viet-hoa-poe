$ErrorActionPreference = 'Stop'
$packageDir = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $packageDir 'PoE2VietHoa.exe'
if (-not (Test-Path $exe)) { throw "Chua co PoE2VietHoa.exe — chay Build.bat truoc." }

$publicDesktop = [Environment]::GetFolderPath('CommonDesktopDirectory')
$lnkGame = Join-Path $publicDesktop 'Path of Exile 2.lnk'
$lnkBackup = Join-Path $publicDesktop 'Path of Exile 2 (chi game GGG).lnk'

if (-not (Test-Path $lnkGame)) {
  throw "Khong thay shortcut: $lnkGame"
}

if (-not (Test-Path $lnkBackup)) {
  Copy-Item -LiteralPath $lnkGame -Destination $lnkBackup -Force
  Write-Host "Backup shortcut goc: $lnkBackup"
}

$wsh = New-Object -ComObject WScript.Shell
$sc = $wsh.CreateShortcut($lnkGame)
$sc.TargetPath = $exe
$sc.Arguments = ''
$sc.WorkingDirectory = $packageDir
$sc.Description = 'Path of Exile 2 — chon Viet Hoa hoac English (overlay)'
$sc.Save()

Write-Host "Da gan icon Path of Exile 2 tren Desktop cong cong -> PoE2VietHoa.exe"
Write-Host "Khoi phuc: xoa .lnk game, doi ten file (chi game GGG).lnk thanh Path of Exile 2.lnk"