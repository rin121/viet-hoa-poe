@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo Tat game truoc khi patch tieng Viet.
taskkill /IM PathOfExile_x64.exe /F >nul 2>&1
taskkill /IM PathOfExile.exe /F >nul 2>&1
taskkill /IM PoE2VietHoa.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul

set "EXTRACT=%~dp0tools\ExtractKnown\bin\Release\net8.0\ExtractKnown.exe"
set "GGPK=%~dp0..\Content.ggpk"
set "BACKUP=%~dp0backup-ggpk"
echo Khoi phuc file English goc (khong lay ban da patch)...
python "%~dp0tools\restore_english_cdn.py"
if errorlevel 1 (
  echo restore_english_cdn.py that bai
  pause
  exit /b 1
)

echo Generate + build blob dich (giu bulk da dich, khong ghi de)...
python "%~dp0tools\translate_currency_items.py"
python "%~dp0tools\generate_bulk_translations.py"
python "%~dp0tools\translate_game_text.py"
python "%~dp0tools\fix_truncated_translations.py"
python "%~dp0tools\fix_currency_quality.py"
python "%~dp0tools\fix_quest_scripts.py"
python "%~dp0tools\translate_skill_descriptions.py" --strip-gem-names
python "%~dp0tools\translate_skill_descriptions.py" --mt
rem fix_format_strings hay pha dịch quest — bỏ tạm; restore_full_vi + rebuild đủ cho patch item/UI
python "%~dp0tools\restore_full_vi.py"
python "%~dp0tools\pack_inplace_vi.py"
if errorlevel 1 (
  echo pack_inplace_vi.py that bai
  pause
  exit /b 1
)

set "GGPK=%~dp0..\Content.ggpk"
set "PATCH=%~dp0tools\InPlacePatch\bin\Release\net8.0\InPlacePatch.exe"
set "DIR=%~dp0data\ggpk-vi-inplace"

if not exist "%GGPK%" (
  echo Khong thay Content.ggpk
  pause
  exit /b 1
)
if not exist "%PATCH%" (
  echo Chua co InPlacePatch.exe
  pause
  exit /b 1
)

"%PATCH%" "%GGPK%" "%DIR%"
echo.
echo Patch in-place xong. Mo game va hover item.
pause
endlocal
