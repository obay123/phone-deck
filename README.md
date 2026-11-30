# Phone Deck

Use your Android phone as a deck for your Windows laptop: open apps, quick actions, music and volume, mic, live touch screen, mouse and keyboard, end tasks, clipboard and files. Everything stays on your own network: no account, no cloud.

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

## Files

- `server.py`: the PC server. `live.py`: live screen. `wintouch.py`: touch. `winextras.py`: icons, programs, brightness.
- `web/`: the phone page.
- `check-connection.bat`: finds out why it is slow. It changes nothing.
