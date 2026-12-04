# Phone Deck

Use your Android phone as a stream-deck / remote for this PC.

## Start
Double-click `start-deck.bat` (keep the window open). First time it asks for admin once to open port 8765 in the firewall.

## Connect the phone
- **Wi-Fi (easiest):** phone on the same Wi-Fi as the PC → scan the QR code in the window with the phone camera → open in Chrome.
- **USB cable (no install):** plug the phone in, turn on Settings > Connection & sharing > USB tethering, set the new network to Private in Windows, scan the new QR code in the deck window.
- **Phone hotspot:** turn it on with the 5 GHz band, connect the laptop to it, set it to Private, scan the new QR code.
- **Slow?** run `check-connection.bat`.
- Make it an app: Chrome ⋮ → **Add to Home screen**.

## Files
- `server.py` — PC server (Python). `web/index.html` — phone UI.
- `winextras.py` — app icons, installed programs, screen brightness.
- `config.json` — your key, port, apps, deck layout, own keys and colors (all editable from the phone).
- `old/` — earlier versions.
- Lost phone / want a new key: delete `"key"` from `config.json` and restart.
