@echo off
REM Phone Deck - starts the PC server in the system tray (right-click the icon near the clock).
REM   start-deck.bat console   runs it in this window instead, with the QR code printed here.
cd /d "%~dp0"
REM One-time: allow ports 8765 (deck) and 8766 (encrypted, for the app) on private networks (asks for admin once)
netsh advfirewall firewall show rule name="Phone Deck" >nul 2>&1
if errorlevel 1 (
  echo Adding firewall rule for port 8765 - click Yes on the admin prompt...
  powershell -NoProfile -Command "Start-Process netsh -Verb RunAs -Wait -ArgumentList 'advfirewall firewall add rule name=\"Phone Deck\" dir=in action=allow protocol=TCP localport=8765 profile=private,domain'"
)
netsh advfirewall firewall show rule name="Phone Deck TLS" >nul 2>&1
if errorlevel 1 (
  echo Adding firewall rule for the app's encrypted port 8766 - click Yes on the admin prompt...
  powershell -NoProfile -Command "Start-Process netsh -Verb RunAs -Wait -ArgumentList 'advfirewall firewall add rule name=\"Phone Deck TLS\" dir=in action=allow protocol=TCP localport=8766 profile=private,domain'"
)
REM If the phone is connected by USB with debugging on, also forward over the cable
where adb >nul 2>&1 && (adb reverse tcp:8765 tcp:8765 >nul 2>&1 & adb reverse tcp:8766 tcp:8766 >nul 2>&1)
python -c "import sys; assert sys.version_info >= (3, 11)" >nul 2>&1 || (echo Phone Deck needs Python 3.11 or newer: https://www.python.org/downloads/ & pause & exit /b 1)
python -c "import pycaw, PIL, pystray, cryptography, soundcard, winrt.windows.media.control" >nul 2>&1 || python -m pip install -r requirements.txt
if /i "%~1"=="console" (
  python server.py
  pause
  exit /b
)
start "" pythonw server.py --tray
echo Phone Deck is running in the tray, near the clock. Right-click its icon for the QR code.
timeout /t 4 >nul
