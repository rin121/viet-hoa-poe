@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist "..\PathOfExile_x64.exe" (
  echo.
  echo [PoE2 Viet Hoa] Sai vi tri cai dat.
  echo Giai nen folder PoE2-VietHoa CANH PathOfExile_x64.exe ^(cung thu muc game^).
  echo.
  pause
  exit /b 1
)

if not exist "config.ini" (
  copy /Y "config.defaults.ini" "config.ini" >nul
  echo Da tao config.ini tu mac dinh.
)

if not exist "PoE2VietHoa.exe" (
  echo.
  echo [PoE2 Viet Hoa] Chua co PoE2VietHoa.exe — chay Build.bat truoc hoac tai ban release.
  echo.
  pause
  exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\Hook-Public-Shortcut.ps1"
if errorlevel 1 (
  echo Khong gan duoc icon "Path of Exile 2" tren Desktop cong cong ^(thu chay bat Administrator^).
  pause
  exit /b 1
)

echo.
echo === XONG ===
echo Bam icon "Path of Exile 2" tren Desktop ^(Public^) — chon Tieng Viet hoac English.
echo Tick "Nho lua chon" neu muon lan sau mo thang.
echo Backup game goc: "Path of Exile 2 (chi game GGG).lnk" cung cho.
echo.
pause
endlocal