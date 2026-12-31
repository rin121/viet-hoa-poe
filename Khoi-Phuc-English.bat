@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

echo Tat game truoc khi khoi phuc English.
taskkill /IM PathOfExile_x64.exe /F >nul 2>&1
taskkill /IM PathOfExile.exe /F >nul 2>&1
taskkill /IM PoE2VietHoa.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul

set "GGPK=%~dp0..\Content.ggpk"
set "PATCH=%~dp0tools\InPlacePatch\bin\Release\net8.0\InPlacePatch.exe"
set "BAK=%~dp0backup-ggpk"
set "RESTORE=%~dp0data\ggpk-en-restore"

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
if not exist "%BAK%" (
  echo Khong thay backup-ggpk
  pause
  exit /b 1
)

mkdir "%RESTORE%" >nul 2>&1
copy /Y "%BAK%\*.datc64" "%RESTORE%\" >nul
copy /Y "%BAK%\*.csd" "%RESTORE%\" >nul

"%PATCH%" "%GGPK%" "%RESTORE%"
python "%~dp0tools\vi\apply.py" restore

set "LOOSE=%~dp0..\Data\Balance"
if exist "%LOOSE%\BaseItemTypes.datc64" del /F /Q "%LOOSE%\BaseItemTypes.datc64"
if exist "%LOOSE%\ClientStrings.datc64" del /F /Q "%LOOSE%\ClientStrings.datc64"

echo.
echo Da khoi phuc cac bang chu English trong GGPK.
pause
endlocal
