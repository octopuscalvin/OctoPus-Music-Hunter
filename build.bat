@echo off
title Build OctoPus Music Hunter
cd /d "%~dp0"

if exist "ui\dev-mock.js" del /q "ui\dev-mock.js"

python -m PyInstaller --noconfirm --clean --onefile --windowed ^
  --name "OctoPus Music Hunter" ^
  --icon "assets\icon.ico" ^
  --add-data "ui;ui" ^
  --add-data "assets;assets" ^
  --collect-submodules webview ^
  --hidden-import clr ^
  octopus_music_hunter.py
if errorlevel 1 (
  echo.
  echo  [BUILD FAILED]
  pause
  exit /b 1
)

echo.
echo  Built: dist\OctoPus Music Hunter.exe
