"""Finds out whether a slow deck comes from the laptop, the network or the deck itself. Changes nothing."""
import ctypes
import json
import re
import subprocess
import time
import urllib.request
from pathlib import Path

PORT = json.loads((Path(__file__).parent / "config.json").read_text(encoding="utf-8")).get("port", 8765)


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, errors="replace")
    return r.stdout.strip()


def ping(ip, n=12):
    out = subprocess.run(["ping", "-n", str(n), "-w", "1500", ip], capture_output=True, text=True, errors="replace").stdout
    t = [int(x) for x in re.findall(r"[=<](\d+)ms TTL", out)]
    return (sorted(t)[len(t) // 2], max(t), n - len(t)) if t else None


def show(name, r):
    if r:
        print(f"  {name:<22} usually {r[0]} ms, worst {r[1]} ms, lost {r[2]}")
    else:
        print(f"  {name:<22} no answer")


print("\n  Checking, about 30 seconds...\n")
deck = None
try:
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(4):  # the first one includes warming up
        t = time.time()
        op.open(f"http://127.0.0.1:{PORT}/", timeout=5).read()
        ms = round((time.time() - t) * 1000)
        deck = ms if deck is None else min(deck, ms)
except Exception:
    pass
print(f"  Deck on this laptop    {'not running' if deck is None else str(deck) + ' ms'}")


class Power(ctypes.Structure):
    _fields_ = [("ac", ctypes.c_ubyte), ("flag", ctypes.c_ubyte), ("pct", ctypes.c_ubyte), ("sav", ctypes.c_ubyte),
                ("a", ctypes.c_ulong), ("b", ctypes.c_ulong)]


p = Power()
ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(p))
battery = p.ac == 0
print(f"  Power                  {'battery' if battery else 'charger'}, {p.pct}%")
wifi = ps("netsh wlan show interfaces | Select-String '^\\s+(SSID|Band|Channel|Signal)\\s' | % { ($_.Line -replace '\\s+',' ').Trim() }")
for line in wifi.splitlines():
    print("  Wi-Fi                 ", line)
nets = ps("Get-NetConnectionProfile | % { $_.Name + '|' + $_.InterfaceAlias + '|' + $_.NetworkCategory }")
public = False
for line in nets.splitlines():
    n, alias, cat = line.split("|")
    if alias.startswith("vEthernet"):
        continue
    public |= cat == "Public"
    print(f"  Network                {n} ({alias}): {cat}" + ("   <- Windows blocks the phone here" if cat == "Public" else ""))
gws = ps("Get-NetIPConfiguration | ? { $_.IPv4DefaultGateway -and $_.NetAdapter.Status -eq 'Up' } | % { $_.IPv4DefaultGateway.NextHop }").split()
phones = ps(f"Get-NetTCPConnection -LocalPort {PORT} -State Established -ErrorAction SilentlyContinue | % RemoteAddress "
            "| ? { $_ -notmatch '^(127\\.|::1)' } | Select-Object -Unique").split()
print()
worst = 0
for ip in gws:
    r = ping(ip)
    show("Router / phone " + ip, r)
    worst = max(worst, r[0] if r else 0)
for ip in [x for x in phones if x not in gws]:
    r = ping(ip)
    show("Deck phone " + ip, r)
    worst = max(worst, r[0] if r else 0)
if not phones:
    print("  Deck phone             not connected now (open the deck on it, then run this again)")

print("\n  RESULT")
if public:
    print("  - Network is Public: the phone cannot connect. Set it to Private if you trust it.")
if deck is None:
    print("  - The deck is not running. Start start-deck.bat.")
elif deck > 150:
    print("  - The deck itself is slow on this laptop.")
if not gws:
    print("  - No network.")
elif worst > 40 and battery:
    print("  - The network is slow, and the laptop is on battery. Plug the charger in and run this again:")
    print("    faster = the battery setting; still slow = the network.")
elif worst > 40:
    print("  - The network is slow, and the laptop is on the charger: the problem is the Wi-Fi/router, not the battery.")
    print("    Use the cable (USB tethering) or the phone's 5 GHz hotspot.")
elif worst or gws:
    print("  - The network is fast." + (" The deck should feel fast too." if deck is not None and deck <= 150 else ""))
print()
