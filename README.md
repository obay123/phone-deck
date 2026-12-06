# Phone Deck

Use your Android phone as a deck for your Windows or Linux laptop: open apps, quick actions, music and volume, mic, live touch screen, mouse and keyboard, end tasks, clipboard and files. Everything stays on your own network: no account, no cloud.

On Linux, see [Linux (GNOME)](#linux-gnome) below.

## You need

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.11 or newer (tick **Add python.exe to PATH**), or run `winget install Python.Python.3.13`
- Android phone with Chrome, on the same Wi-Fi as the laptop
- Optional, for the smooth 60 fps screen: `winget install Gyan.FFmpeg`

## Start

1. On this page: **Code > Download ZIP**, then unzip it (or `git clone`).
2. Double-click `start-deck.bat` and keep the window open. The first time, it installs what it needs and asks for admin once to open port 8765 on private networks. If Windows asks about Python, allow **Private networks**.
3. Scan the QR code in the window with the phone camera and open it in Chrome.
4. Tap **Go horizontal**. To make it an app: Chrome menu > **Add to Home screen**.

Your own key, apps and layout are made on the first start and saved in `config.json` on your laptop.

## The page does not load?

- The laptop and phone must be on the same network, and not a guest Wi-Fi.
- Windows: Settings > Network & internet > your network > **Private network** (only for a network you trust). New networks start as Public, and that blocks the phone.
- If the window shows more than one QR code, try the other one.
- Slow? Run `check-connection.bat`. 5 GHz Wi-Fi or the phone's own 5 GHz hotspot is fastest.
- USB cable: turn on **USB tethering** on the phone and scan the new QR code.

## Keep it safe

- Anyone with your QR code or key can control your PC on your network. Do not share it, and do not share `config.json`.
- Use it on networks you trust, and never open port 8765 to the internet: the connection is not encrypted.
- New key: close the deck, delete the `"key"` line in `config.json`, and start again.

## Optional: "Start system" key

A big key that runs your own `.bat` file. Add this to `config.json` and restart:

```json
"system": { "bat": "C:\\path\\to\\start.bat", "process": "php.exe", "args": "artisan" }
```

`process` and `args` are optional: they tell the key when the system is running.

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
- `platform_win.py`, `wintouch.py`, `winextras.py`: the Windows side (input, sound, music, windows, touch, icons, brightness).
- `platform_linux.py`, `gnome.py`: the Linux side. `linux/`: the GNOME extension. `start-deck.sh`: starts it on Linux.
- `web/`: the phone page.
- `check-connection.bat`: finds out why it is slow. It changes nothing.
