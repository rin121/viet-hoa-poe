@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8

echo Tat game truoc khi patch tieng Viet.
taskkill /IM PathOfExile_x64.exe /F >nul 2>&1
taskkill /IM PathOfExile.exe /F >nul 2>&1
taskkill /IM PoE2VietHoa.exe /F >nul 2>&1
timeout /t 2 /nobreak >nul

if not exist "%~dp0..\Content.ggpk" (
  echo Khong thay Content.ggpk
  pause
  exit /b 1
)

rem Ban dich nam trong data\vi, file da dong goi nam trong data\ggpk-vi-new.
rem Neu game len phien ban moi, tai lai ban goc va dong goi lai.
python "%~dp0tools\vi\apply.py" prepare
if errorlevel 1 goto fail

rem Sao luu file dang dung vao data\ggpk-vi-backup, va vao game roi kiem tra lai.
python "%~dp0tools\vi\apply.py" all
if errorlevel 1 goto fail

echo.
echo Patch tieng Viet xong. Muon quay lai ban truoc: python tools\vi\apply.py rollback
pause
exit /b 0

:fail
echo Patch that bai, xem thong bao o tren.
pause
exit /b 1
