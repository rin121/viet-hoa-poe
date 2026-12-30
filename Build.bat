@echo off
setlocal
cd /d "%~dp0"
cd src\PoE2VietHoa

REM Single-file chỉ gói managed; native (WPF) phải nằm cạnh exe — gói cả vào exe sẽ crash SetWindowLongPtr.
dotnet publish -c Release -r win-x64 --self-contained true ^
  -p:PublishSingleFile=true ^
  -p:IncludeNativeLibrariesForSelfExtract=false ^
  -o "..\..\publish-temp"

if errorlevel 1 exit /b 1

copy /Y "..\..\publish-temp\PoE2VietHoa.exe" "..\..\PoE2VietHoa.exe" >nul
for %%F in ("..\..\publish-temp\*.dll") do copy /Y "%%~fF" "..\.." >nul
echo.
echo Da build: PoE2VietHoa.exe
endlocal