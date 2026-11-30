@echo off
REM Phone Deck - starts the PC server. Keep this window open.
cd /d "%~dp0"
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1
if errorlevel 1 (
  echo Python 3.11 or newer is needed. Run this, then start the deck again:
  echo.
  echo   winget install Python.Python.3.13
  echo.
  pause
  exit /b 1
)
REM One-time: allow port 8765 through Windows Firewall on private networks (asks for admin once)
netsh advfirewall firewall show rule name="Phone Deck" >nul 2>&1
if errorlevel 1 (
  echo Adding firewall rule for port 8765 - click Yes on the admin prompt...
  powershell -NoProfile -Command "Start-Process netsh -Verb RunAs -Wait -ArgumentList 'advfirewall firewall add rule name=\"Phone Deck\" dir=in action=allow protocol=TCP localport=8765 profile=private,domain'"
)
REM If the phone is connected by USB with debugging on, also forward over the cable
where adb >nul 2>&1 && adb reverse tcp:8765 tcp:8765 >nul 2>&1
python -c "import psutil, qrcode, comtypes, pycaw, PIL, winrt.windows.storage.streams, winrt.windows.media.control" >nul 2>&1 || python -m pip install -r requirements.txt
python server.py
pause
