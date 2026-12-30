# Áp dụng PathOfExile.tmp → PathOfExile.exe khi launcher GGG không copy được (file bị khóa)
$ErrorActionPreference = 'Stop'
$packageDir = Split-Path -Parent $PSScriptRoot
$gameDir = Split-Path -Parent $packageDir
$exe = Join-Path $gameDir 'PathOfExile.exe'
$tmp = Join-Path $gameDir 'PathOfExile.tmp'
$bak = Join-Path $gameDir 'PathOfExile.exe.viethoa-bak'

foreach ($n in @('PoE2VietHoa', 'PathOfExile_x64', 'PathOfExile')) {
  Get-Process -Name $n -ErrorAction SilentlyContinue | Stop-Process -Force
}

if (-not (Test-Path $tmp)) {
  Write-Host "Khong thay PathOfExile.tmp — chay PathOfExile_x64.exe truoc de tai patch."
  pause
  exit 1
}

function Test-CanWriteExe {
  try {
    $fs = [IO.File]::Open($exe, 'Open', 'ReadWrite', 'None')
    $fs.Close()
    return $true
  } catch {
    return $false
  }
}

$wait = 0
while (-not (Test-CanWriteExe) -and $wait -lt 30) {
  Write-Host "PathOfExile.exe dang bi khoa — dong Cursor/tab mo file exe, tat scan, cho $wait/30..."
  Start-Sleep -Seconds 2
  $wait += 2
}

if (-not (Test-CanWriteExe)) {
  Write-Host @"

Van khong ghi duoc PathOfExile.exe.
- Dong Cursor/VS neu dang mo exe trong editor
- Task Manager: tat moi process lien quan PoE
- Khoi dong lai may neu can
"@
  pause
  exit 1
}

if (Test-Path $exe) {
  Copy-Item -Force $exe $bak
  Write-Host "Backup: $bak"
}

Copy-Item -Force $tmp $exe
Remove-Item -Force $tmp
Write-Host "Da ap patch: PathOfExile.tmp -> PathOfExile.exe"
Write-Host "Mo game bang PathOfExile_x64.exe hoac shortcut Viet Hoa."
pause