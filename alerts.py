"""Alerts for the phone: PC notifications, low battery, and the PC losing its Wi-Fi or internet.

The server keeps the last alerts in a list with rising ids. The phone asks for the ones newer than the
last id it saw (in /api/status), so nothing is lost while the phone looks away for a moment.
"""
import re
import socket
import subprocess
import sys
import threading
import time
from collections import deque

import psutil


class Alerts:
    def __init__(self, keep=40):
        self.lock, self.items, self.seq = threading.Lock(), deque(maxlen=keep), 0

    def add(self, kind, title, body="", app=""):
        with self.lock:
            self.seq += 1
            self.items.append({"id": self.seq, "kind": kind, "title": str(title)[:200], "body": str(body)[:600],
                               "app": str(app)[:80], "at": int(time.time())})

    def after(self, n):
        with self.lock:
            return self.seq, [x for x in self.items if x["id"] > n]


ALERTS = Alerts()


def _clock(t):
    return time.strftime("%H:%M", time.localtime(t))


def _long(s):
    s = int(s)
    if s < 60:
        return f"{s} seconds"
    if s < 3600:
        return f"{round(s / 60)} min"
    return f"{s // 3600} h {s % 3600 // 60} min"


# ---------------------------------------------------------------- PC notifications
TAGS = re.compile(r"<[^>]+>")


def notification(app, title, body):
    body = TAGS.sub("", body or "").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
    body = re.sub(r"\n\s*\n+", "\n", body).strip()
    title = TAGS.sub("", title or "").strip()
    if (title or body) and app != "Phone Deck":  # the deck's own timer: the phone already shows it
        ALERTS.add("notify", title or app, body, app)


# ---------------------------------------------------------------- battery
def watch_battery():
    level, was_plugged = 0, None  # level 0 fine, 1 low, 2 very low
    while True:
        try:
            b = psutil.sensors_battery()
        except Exception:
            b = None
        if b:
            p, plugged = round(b.percent), bool(b.power_plugged)
            if plugged or p > 25:
                level = 0
            elif p <= 10 and level < 2:
                level = 2
                ALERTS.add("battery", f"PC battery very low: {p}%", "Plug in the charger now. The PC will turn off soon.")
            elif p <= 20 and level < 1:
                level = 1
                ALERTS.add("battery", f"PC battery low: {p}%", "Plug in the charger.")
            if was_plugged and not plugged:
                ALERTS.add("battery", "Charger unplugged", f"The PC runs on battery now ({p}%).")
            was_plugged = plugged
        time.sleep(15)


# ---------------------------------------------------------------- network
def _routed():
    """True when the PC has a way out (Wi-Fi, cable or hotspot): no packet is sent."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        s.close()
        return True
    except OSError:
        return False


def _online():
    for host in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            socket.create_connection(host, 3).close()
            return True
        except OSError:
            pass
    return False


def wifi_name():
    try:
        if sys.platform == "win32":
            out = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=4,
                                 creationflags=0x08000000).stdout
            m = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M)
        else:
            out = subprocess.run(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"], capture_output=True, text=True,
                                 timeout=4).stdout
            m = re.search(r"^yes:(.+)$", out, re.M)
        return m.group(1).strip() if m else None
    except Exception:
        return None


def watch_network():
    down, net_down, fails, n = None, None, 0, 0
    while True:
        time.sleep(5)
        n += 1
        if not _routed():
            if down is None:
                down, net_down, fails = time.time(), None, 0
            continue
        if down is not None:
            gone = time.time() - down
            if gone >= 10:  # the phone could not reach the PC: tell it once it is back
                name = wifi_name()
                ALERTS.add("net", "The PC's Wi-Fi was disconnected",
                           f"For {_long(gone)}, from {_clock(down)} to {_clock(time.time())}."
                           + (f" Now on {name}." if name else ""))
            down = None
        if n % 3:
            continue  # the internet every 15 seconds
        if _online():
            if net_down is not None:
                ALERTS.add("net", "Internet is back on the PC", f"It was out for {_long(time.time() - net_down)}.")
            net_down, fails = None, 0
        else:
            fails += 1
            if fails == 2 and net_down is None:
                net_down = time.time() - 15
                name = wifi_name()
                ALERTS.add("net", "The PC has no internet",
                           f"It is on {name or 'the network'}, but the internet does not answer.")


def start(watch_notifications=None):
    threading.Thread(target=watch_battery, daemon=True, name="battery").start()
    threading.Thread(target=watch_network, daemon=True, name="network").start()
    if watch_notifications:
        try:
            watch_notifications(notification)
            return True
        except Exception as e:
            print(f"  PC notifications cannot reach the phone: {e}\n", flush=True)
    return False
