# Phone Deck

Use your Android phone as a deck for your Windows or Linux laptop: open apps, quick actions, music and volume, mic, live touch screen, mouse and keyboard, end tasks, clipboard and files. Everything stays on your own network: no account, no cloud.

On Linux, see [Linux (GNOME)](#linux-gnome) below.

## You need

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.11 or newer (tick **Add python.exe to PATH**), or run `winget install Python.Python.3.13`
- Android phone with Chrome, on the same Wi-Fi as the laptop
- Optional, for the smooth 60 fps screen: `winget install Gyan.FFmpeg`

## Start
Double-click `start-deck.bat` (keep the window open). First time it asks for admin once to open port 8765 in the firewall.

## Connect the phone
- **Wi-Fi (easiest):** phone on the same Wi-Fi as the PC → scan the QR code in the window with the phone camera → open in Chrome.
- **USB cable (no install):** plug the phone in, turn on Settings > Connection & sharing > USB tethering, set the new network to Private in Windows, scan the new QR code in the deck window.
- **Phone hotspot:** turn it on with the 5 GHz band, connect the laptop to it, set it to Private, scan the new QR code.
- **Slow?** run `check-connection.bat`.
- Make it an app: Chrome ⋮ → **Add to Home screen**.

## Alerts

The phone shows a banner and vibrates when:
- an app on the PC shows a notification (Linux/GNOME only for now),
- the PC battery drops to 20% or 10%, or the charger is unplugged,
- the PC has no internet, or comes back after its Wi-Fi was off,
- the phone loses the PC.

They show while the deck is open on the phone. Turn each kind on or off, and see the last 40, in **Tools > Alerts**.
To keep PC notifications on the PC only, add `"notifications": false` to `config.json`.

## Linux (GNOME)

Works on GNOME 45 or newer, on Wayland or X11: Ubuntu, Zorin OS, Fedora Workstation, Debian GNOME and others. The screen, touch, mouse, keyboard and clipboard go through GNOME's own remote desktop interface, so nothing asks for permission and nothing needs root.

1. Download or `git clone` this folder.
2. In a terminal in the folder, run `./start-deck.sh` and keep it open. The first time it:
   - installs what is missing with `apt` (asks for your password): `python3-gi`, `python3-venv`, GStreamer with PipeWire,
   - makes a `.venv` with the Python packages,
   - installs the small **Phone Deck helper** GNOME extension (the window list, see below),
   - if the `ufw` firewall is on, offers to open port 8765 for your local network only.
3. Scan the QR code with the phone camera and open it in Chrome, as on Windows.

**Log out and back in once** after the first start: GNOME loads new extensions only at login. Until then everything works except the window list on the Tasks page, smart actions and "show the open window" when you tap an app.

While the phone uses the mouse, keyboard or screen, GNOME shows a sharing icon in the top bar. That is the deck.

Good to know:
- Text is typed as keys on a Latin keyboard layout. Other letters, or any text while a layout like Arabic is active, are pasted instead (they go through the clipboard).
- Windows shortcuts on the deck do the GNOME thing: Task view opens Activities, Snip opens the screenshot tool, Task Manager opens System Monitor, Desktop left and right switch workspaces.
- Not on Fedora or Arch? Install the same packages by hand: PyGObject, `wireplumber`, and GStreamer with the `pipewiresrc`, `mp4mux` and `x264enc` (or VA) elements.
- The "Start system" key takes a script: `"system": { "script": "/home/me/start.sh", "process": "php", "args": "artisan" }`.
- `check-connection.bat` is Windows only.

## Files

- `server.py`: the PC server, for both systems. `live.py`: live screen and instant input. `alerts.py`: notifications, battery and network alerts.
- `features.py`, `smart.py`, `senses.py`, `senses2.py`, `phonemedia.py`, `plugins/`: the 2.0 extras (routines, layouts, sound mixes, plugins, smart and sense features, phone sound/mic/camera). Windows only for now, except routines, live values and plugins.
- `platform_win.py`, `wintouch.py`, `winextras.py`, `tray.py`: the Windows side (input, sound, music, windows, touch, icons, brightness, tray icon).
- `platform_linux.py`, `gnome.py`: the Linux side. `linux/`: the GNOME extension. `start-deck.sh`: starts it on Linux.
- `android/`: the Android app. Its pairing is Windows only; on Linux connect with the QR code.
- `web/`: the phone page.
- `config.json`: your key, port, apps, deck layout, own keys and colors (all editable from the phone).
- `check-connection.bat`: finds out why it is slow. It changes nothing.
- Lost phone / want a new key: delete `"key"` from `config.json` and restart.
- Updates from the phone install on Windows only. On Linux use `git pull`.
