@echo off
chcp 65001 >nul
echo === Beluvu Launcher: build exe ===
python --version || (echo Python not found. Install Python 3.12+ from python.org, tick "Add Python to PATH", then run again. & pause & exit /b 1)
python -m pip install --upgrade pip || (echo pip failed & pause & exit /b 1)
python -m pip install -r requirements.txt || (echo Dependencies failed to install & pause & exit /b 1)
python -m unittest discover -s test || (echo Tests failed, build stopped & pause & exit /b 1)
python -m PyInstaller --noconfirm --clean --onedir --windowed --name "BeluvuLauncher" --icon "assets\icon.ico" --add-data "web;web" --add-data "agent;agent" --exclude-module tkinter --exclude-module unittest --exclude-module pydoc --collect-all webview --collect-all PyQt6 main.py || (echo Build failed & pause & exit /b 1)
powershell -NoProfile -Command "Compress-Archive -Path 'dist\BeluvuLauncher' -DestinationPath 'dist\BeluvuLauncher.zip' -Force" || (echo Zip failed & pause & exit /b 1)
echo.
echo Done! Folder: dist\BeluvuLauncher  (run BeluvuLauncher.exe inside it)
echo Archive for players: dist\BeluvuLauncher.zip (distribute only this archive). Source code is closed (see LICENSE).
pause
