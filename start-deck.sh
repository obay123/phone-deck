#!/usr/bin/env bash
# Phone Deck - starts the PC server on Linux (GNOME). Keep this window open.
cd "$(dirname "$(readlink -f "$0")")" || exit 1

if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
  echo "Python 3.10 or newer is needed:  sudo apt install python3"
  exit 1
fi

# System parts pip cannot install: GObject (GNOME's D-Bus), GStreamer with PipeWire (the live screen)
missing=()
python3 -c 'import gi' 2>/dev/null || missing+=(python3-gi)
python3 -c 'import venv, ensurepip' 2>/dev/null || missing+=(python3-venv)
command -v wpctl >/dev/null || missing+=(wireplumber)
command -v gst-launch-1.0 >/dev/null || missing+=(gstreamer1.0-tools)
if command -v gst-inspect-1.0 >/dev/null; then
  gst-inspect-1.0 pipewiresrc >/dev/null 2>&1 || missing+=(gstreamer1.0-pipewire)
  gst-inspect-1.0 mp4mux >/dev/null 2>&1 || missing+=(gstreamer1.0-plugins-good)
  gst-inspect-1.0 x264enc >/dev/null 2>&1 || gst-inspect-1.0 vah264enc >/dev/null 2>&1 || missing+=(gstreamer1.0-plugins-ugly)
fi
if [ ${#missing[@]} -gt 0 ]; then
  echo "Installing what the deck needs: ${missing[*]}"
  sudo apt install -y "${missing[@]}" || { echo "Install them, then start the deck again."; exit 1; }
fi

# Our own Python packages, next to the system ones (so GObject is found)
if [ ! -x .venv/bin/python ]; then
  python3 -m venv --system-site-packages .venv || exit 1
fi
.venv/bin/python -c 'import psutil, qrcode, PIL, gi' 2>/dev/null || .venv/bin/python -m pip install -q -r requirements-linux.txt || exit 1

# The small GNOME extension for the window list (Tasks page, smart actions, "show the open window")
UUID=phonedeck@phonedeck.local
EXT="$HOME/.local/share/gnome-shell/extensions/$UUID"
if command -v gnome-extensions >/dev/null; then
  if ! diff -rq "linux/$UUID" "$EXT" >/dev/null 2>&1; then
    mkdir -p "$EXT" && cp -r "linux/$UUID/." "$EXT/"
    echo "Installed the Phone Deck GNOME extension. Log out and back in once, and it turns on by itself."
  fi
  gnome-extensions enable "$UUID" 2>/dev/null
fi

# One time: open port 8765 in the ufw firewall for the local network (asks for your password once)
if [ ! -e .ufw-ok ] && systemctl is-active --quiet ufw 2>/dev/null; then
  echo "The firewall (ufw) is on. Allow phones on your local network to reach port 8765?"
  read -r -p "[Y/n] " a
  if [ -z "$a" ] || [ "$a" = y ] || [ "$a" = Y ]; then
    for net in 192.168.0.0/16 10.0.0.0/8 172.16.0.0/12; do
      sudo ufw allow from "$net" to any port 8765 proto tcp comment "Phone Deck" >/dev/null
    done && touch .ufw-ok && echo "Done."
  fi
fi

# If the phone is connected by USB with debugging on, also forward over the cable
command -v adb >/dev/null && adb reverse tcp:8765 tcp:8765 >/dev/null 2>&1

exec .venv/bin/python server.py
