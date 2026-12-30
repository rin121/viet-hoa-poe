$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$log = Join-Path $root "data\npc-mt-run.log"
function Log($m) { $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"; "$ts $m" | Tee-Object -FilePath $log -Append }

Log "=== NPC MT + build + patch start ==="
Set-Location (Join-Path $root "tools")
Log "generate_bulk_translations.py"
python (Join-Path $root "tools\generate_bulk_translations.py") 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "generate FAILED exit $LASTEXITCODE"; exit 1 }
Log "translate_game_text.py"
python (Join-Path $root "tools\translate_game_text.py") 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "translate FAILED exit $LASTEXITCODE"; exit 1 }

Log "build_vi_patch.py"
python (Join-Path $root "tools\build_vi_patch.py") 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "build FAILED"; exit 1 }

Log "kill game"
foreach ($proc in @("PathOfExile.exe", "PathOfExile_x64.exe", "PoE2VietHoa.exe")) {
  cmd /c "taskkill /IM $proc /F 2>nul" | Out-Null
}
Start-Sleep -Seconds 3

$ggpk = Join-Path (Split-Path $root -Parent) "Content.ggpk"
$patch = Join-Path $root "tools\InPlacePatch\bin\Release\net8.0\InPlacePatch.exe"
$dir = Join-Path $root "data\ggpk-vi"
Log "InPlacePatch"
& $patch $ggpk $dir 2>&1 | Tee-Object -FilePath $log -Append
if ($LASTEXITCODE -ne 0) { Log "patch FAILED"; exit 1 }

Log "=== DONE NPC full translate + GGPK patch ==="