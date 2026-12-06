"""Phone Deck extras: paired phones, routines, window layouts, sound mixes, clipboard history,
live keys, alerts both ways, plugins and updates. server.py calls init(server) once at start."""
import ctypes
import ctypes.wintypes as wt
import hashlib
import importlib.util
import io
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.request
import zipfile
from collections import deque
from pathlib import Path

import psutil

S = None  # the server module
HERE = Path(__file__).resolve().parent
VERSION = (HERE / "VERSION").read_text().strip() if (HERE / "VERSION").exists() else "2.0.0"
WIN = sys.platform == "win32"
# Windows only; on Linux the parts that need them are not started yet (see platform_linux.py)
u32 = ctypes.WinDLL("user32", use_last_error=True) if WIN else None
k32 = ctypes.WinDLL("kernel32", use_last_error=True) if WIN else None
NO_WINDOW = 0x08000000


def init(server):
    global S
    S = server
    with S.CFG_LOCK:
        for k, v in (("devices", []), ("routines", []), ("layouts", []), ("mixes", [])):
            S.CFG.setdefault(k, v)
    load_plugins()
    if not WIN:  # smart/senses and the clipboard watcher still talk to Windows only
        import smart
        smart.S, smart.F = server, sys.modules[__name__]  # their settings, without their loops
        for fn in (_sampler, _routine_loop):
            threading.Thread(target=fn, daemon=True, name=fn.__name__).start()
        return
    import smart
    smart.init(server, sys.modules[__name__])
    for fn in (_clip_watch, _sampler, _routine_loop):
        threading.Thread(target=fn, daemon=True, name=fn.__name__).start()


def _save():
    S.save_config(S.CFG)


# ================================================================ paired phones
SEEN = {}  # device id or "owner:<ip>" -> (time, ip, name)


def _h(token):
    return hashlib.sha256(token.encode()).hexdigest()


def who(key, ip=""):
    """'owner' for the main key (the QR code), a device id for a paired phone, else None."""
    if not key:
        return None
    if secrets.compare_digest(key.encode(), S.CFG["key"].encode()):
        SEEN["owner:" + ip] = (time.time(), ip, "Browser")
        return "owner"
    h = _h(key)
    for d in S.CFG.get("devices", []):
        if secrets.compare_digest(h, d["hash"]):
            SEEN[d["id"]] = (time.time(), ip, d["name"])
            return d["id"]
    return None


def key_ok(key):
    return who(str(key or "")) is not None


def new_device(name, ip):
    token = secrets.token_urlsafe(24)
    d = {"id": "d" + secrets.token_hex(4), "name": name[:40], "hash": _h(token), "added": int(time.time()), "ip": ip}
    with S.CFG_LOCK:
        S.CFG["devices"] = [x for x in S.CFG.get("devices", []) if x["name"] != d["name"]] + [d]
        _save()
    return token


def devices():
    now, out = time.time(), []
    for d in S.CFG.get("devices", []):
        t = SEEN.get(d["id"], (0, d.get("ip", ""), ""))
        out.append({"id": d["id"], "name": d["name"], "added": d["added"], "ip": t[1], "online": now - t[0] < 20,
                    "seen": int(t[0]) or None})
    for k, (t, ip, _) in SEEN.items():
        if k.startswith("owner:") and now - t < 20:
            out.append({"id": k, "name": "Browser (QR code)", "ip": ip, "online": True, "owner": True})
    return out


def remove_device(dev_id):
    with S.CFG_LOCK:
        S.CFG["devices"] = [x for x in S.CFG.get("devices", []) if x["id"] != dev_id]
        _save()
    SEEN.pop(dev_id, None)


def new_main_key():
    with S.CFG_LOCK:
        S.CFG["key"] = secrets.token_urlsafe(16)
        _save()
    for k in [k for k in SEEN if k.startswith("owner:")]:
        SEEN.pop(k, None)
    return S.CFG["key"]


# ================================================================ HTTPS (for the app)
TLS_DIR = HERE / "tls"


def tls_files():
    """(cert, key, sha256 fingerprint of the certificate). Made once; the app pins the fingerprint."""
    cert, key = TLS_DIR / "cert.pem", TLS_DIR / "key.pem"
    if not cert.exists() or not key.exists():
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.x509.oid import NameOID
        import datetime
        TLS_DIR.mkdir(exist_ok=True)
        k = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Phone Deck " + socket.gethostname()[:40])])
        now = datetime.datetime.now(datetime.timezone.utc)
        c = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(k.public_key())
             .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
             .not_valid_after(now + datetime.timedelta(days=3650)).sign(k, hashes.SHA256()))
        key.write_bytes(k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                        serialization.NoEncryption()))
        cert.write_bytes(c.public_bytes(serialization.Encoding.PEM))
    import ssl
    der = ssl.PEM_cert_to_DER_cert(cert.read_text())
    return cert, key, hashlib.sha256(der).hexdigest()


FP = ""


def pair_code(nonce):
    """The 4 digits both screens show. Made from this PC's certificate, so a stranger in the middle
    (with another certificate) makes the phone show different digits."""
    return "%04d" % (int(hashlib.sha256((FP + ":" + nonce).encode()).hexdigest(), 16) % 10000)


def macs():
    """[(mac, broadcast)] for wake-on-LAN."""
    out = []
    for name, addrs in psutil.net_if_addrs().items():
        if name.startswith("vEthernet"):
            continue
        mac = next((a.address for a in addrs if a.family == psutil.AF_LINK), None)
        for a in addrs:
            if a.family == socket.AF_INET and mac and a.netmask and not a.address.startswith(("127.", "169.254.")):
                ip = [int(x) for x in a.address.split(".")]
                m = [int(x) for x in a.netmask.split(".")]
                out.append({"mac": mac.replace("-", ":").lower(), "bcast": ".".join(str(i | (255 ^ n)) for i, n in zip(ip, m))})
    return out


# ================================================================ clipboard history
CLIPS = deque(maxlen=20)
_CLIP_SKIP = {"seq": None}
if WIN:
    u32.GetClipboardSequenceNumber.restype = wt.DWORD
    u32.OpenClipboard.argtypes = [wt.HWND]
    u32.GetClipboardData.restype = wt.HANDLE
    u32.GetClipboardData.argtypes = [wt.UINT]
    k32.GlobalLock.restype = ctypes.c_void_p
    k32.GlobalLock.argtypes = [wt.HANDLE]
    k32.GlobalUnlock.argtypes = [wt.HANDLE]


def read_clip():
    for _ in range(5):
        if u32.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        return None
    try:
        h = u32.GetClipboardData(13)  # CF_UNICODETEXT
        if not h:
            return None
        p = k32.GlobalLock(h)
        if not p:
            return None
        try:
            return ctypes.wstring_at(p)
        finally:
            k32.GlobalUnlock(h)
    finally:
        u32.CloseClipboard()


def _clip_watch():
    last = u32.GetClipboardSequenceNumber()
    while True:
        time.sleep(0.6)
        try:
            n = u32.GetClipboardSequenceNumber()
            if n == last:
                continue
            last = n
            t = read_clip()
            if not t or not t.strip() or len(t) > 100_000:
                continue
            for i, c in enumerate(CLIPS):
                if c["text"] == t:
                    del CLIPS[i]
                    break
            CLIPS.appendleft({"text": t, "t": int(time.time()), "id": secrets.token_hex(3)})
        except Exception:
            pass


def clips():
    return [{"id": c["id"], "text": c["text"][:400], "long": len(c["text"]) > 400, "t": c["t"]} for c in CLIPS]


def clip_paste(cid):
    c = next((c for c in CLIPS if c["id"] == cid), None)
    if not c:
        raise ValueError("that copy is gone")
    S.set_clipboard(c["text"])
    time.sleep(0.15)
    S.press_combo("ctrl+v")


# ================================================================ live values (for live keys)
LIVE = {}


def _temp():
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "(Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | "
                            "Select-Object -First 1).CurrentTemperature"], capture_output=True, text=True, timeout=8,
                           creationflags=NO_WINDOW)
        v = float(r.stdout.strip())
        return round(v / 10 - 273.15)
    except Exception:
        return None


def _sampler():
    io0, t0, n, temp_ok = psutil.net_io_counters(), time.time(), 0, True
    while True:
        time.sleep(2)
        try:
            io1, t1 = psutil.net_io_counters(), time.time()
            dt = max(0.1, t1 - t0)
            LIVE["down"] = round((io1.bytes_recv - io0.bytes_recv) / dt)
            LIVE["up"] = round((io1.bytes_sent - io0.bytes_sent) / dt)
            io0, t0 = io1, t1
            if n % 3 == 0:
                LIVE["erp"] = S.system_running()
            if temp_ok and n % 15 == 0:
                LIVE["temp"] = _temp()
                temp_ok = LIVE["temp"] is not None  # needs admin on most laptops; stop asking if it fails
            LIVE["clip"] = CLIPS[0]["text"][:60] if CLIPS else ""
            LIVE["plug"] = plugin_live()
            n += 1
        except Exception:
            pass


# ================================================================ sound mixes (presets)
def mix_save(name):
    name = str(name).strip()[:30]
    if not name:
        raise ValueError("give the mix a name")
    apps = S.on_com(S.mixer_state)
    a = S.on_com(S.audio_state)
    m = {"name": name, "master": a.get("volume"), "apps": {x["name"]: x["volume"] for x in apps},
         "mute": [x["name"] for x in apps if x["muted"]]}
    with S.CFG_LOCK:
        S.CFG["mixes"] = [x for x in S.CFG["mixes"] if x["name"] != name][:19] + [m]
        _save()
    return m


def mix_apply(name):
    m = next((x for x in S.CFG.get("mixes", []) if x["name"] == name), None)
    if not m:
        raise ValueError("no such mix")

    def go():
        if m.get("master") is not None:
            S.speaker_ev().SetMasterVolumeLevelScalar(m["master"] / 100, None)
        for pname, vol, _ in S._app_sessions():
            if pname in m["apps"]:
                vol.SetMasterVolume(max(0, min(100, m["apps"][pname])) / 100, None)
                vol.SetMute(1 if pname in m["mute"] else 0, None)
    S.on_com(go)


def mix_remove(name):
    with S.CFG_LOCK:
        S.CFG["mixes"] = [x for x in S.CFG["mixes"] if x["name"] != name]
        _save()


# ================================================================ window layouts
class MONITORINFO(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("rc", wt.RECT), ("work", wt.RECT), ("flags", wt.DWORD)]


if WIN:
    u32.MonitorFromWindow.restype = wt.HMONITOR
    u32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
    u32.GetMonitorInfoW.argtypes = [wt.HMONITOR, ctypes.POINTER(MONITORINFO)]
    u32.GetWindowRect.argtypes = [wt.HWND, ctypes.POINTER(wt.RECT)]
    u32.SetWindowPos.argtypes = [wt.HWND, wt.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wt.UINT]
    u32.ShowWindow.argtypes = [wt.HWND, ctypes.c_int]
    u32.IsZoomed.argtypes = [wt.HWND]


def monitors():
    """[(left, top, right, bottom) work areas, ...], the main screen first."""
    out = []
    PROC = ctypes.WINFUNCTYPE(ctypes.c_int, wt.HMONITOR, wt.HDC, ctypes.POINTER(wt.RECT), wt.LPARAM)

    def cb(hm, hdc, rc, lp):
        mi = MONITORINFO(cb=ctypes.sizeof(MONITORINFO))
        u32.GetMonitorInfoW(hm, ctypes.byref(mi))
        out.append(((mi.rc.left, mi.rc.top, mi.rc.right, mi.rc.bottom), (mi.work.left, mi.work.top, mi.work.right, mi.work.bottom), mi.flags & 1))
        return 1
    u32.EnumDisplayMonitors(None, None, PROC(cb), 0)
    out.sort(key=lambda m: (not m[2], m[0][0], m[0][1]))
    return out


def _app_windows():
    """{deck app name: hwnd} for apps with a window open now."""
    by_exe = {}
    for w in S.list_windows():
        by_exe.setdefault(w["name"].lower(), w["hwnd"])
    out = {}
    for a in S.CFG["apps"]:
        e = S.wx.app_exe_of(a)
        if e and os.path.basename(e).lower() in by_exe:
            out[a["name"]] = by_exe[os.path.basename(e).lower()]
    return out


def layout_save(name):
    name = str(name).strip()[:30]
    if not name:
        raise ValueError("give the layout a name")
    mons, items = monitors(), []
    for app, hwnd in _app_windows().items():
        r = wt.RECT()
        u32.GetWindowRect(hwnd, ctypes.byref(r))
        mi = MONITORINFO(cb=ctypes.sizeof(MONITORINFO))
        u32.GetMonitorInfoW(u32.MonitorFromWindow(hwnd, 2), ctypes.byref(mi))
        wk = (mi.work.left, mi.work.top, mi.work.right, mi.work.bottom)
        idx = next((i for i, m in enumerate(mons) if m[1] == wk), 0)
        W, H = max(1, wk[2] - wk[0]), max(1, wk[3] - wk[1])
        items.append({"app": app, "mon": idx, "max": bool(u32.IsZoomed(hwnd)),
                      "r": [round((r.left - wk[0]) / W, 4), round((r.top - wk[1]) / H, 4),
                            round((r.right - r.left) / W, 4), round((r.bottom - r.top) / H, 4)]})
    if not items:
        raise ValueError("open the apps from your deck first, and place their windows")
    with S.CFG_LOCK:
        S.CFG["layouts"] = [x for x in S.CFG["layouts"] if x["name"] != name][:19] + [{"name": name, "items": items}]
        _save()
    return {"name": name, "apps": [i["app"] for i in items]}


def layout_run(name):
    lay = next((x for x in S.CFG.get("layouts", []) if x["name"] == name), None)
    if not lay:
        raise ValueError("no such layout")
    have = _app_windows()
    for it in lay["items"]:
        if it["app"] not in have and (a := S.find_app(it["app"])):
            S.run_shell(a["cmd"])
    end, todo = time.time() + 15, list(lay["items"])
    mons = monitors()
    while todo and time.time() < end:
        have = _app_windows()
        for it in list(todo):
            hwnd = have.get(it["app"])
            if not hwnd:
                continue
            wk = mons[it["mon"]][1] if it["mon"] < len(mons) else mons[0][1]
            W, H = wk[2] - wk[0], wk[3] - wk[1]
            x, y, w, h = it["r"]
            u32.ShowWindow(hwnd, 9)  # restore
            u32.SetWindowPos(hwnd, None, wk[0] + round(x * W), wk[1] + round(y * H), round(w * W), round(h * H), 0x0004 | 0x0040)
            if it.get("max"):
                u32.ShowWindow(hwnd, 3)
            todo.remove(it)
        time.sleep(0.5)
    return {"placed": len(lay["items"]) - len(todo), "missing": [t["app"] for t in todo]}


def layout_remove(name):
    with S.CFG_LOCK:
        S.CFG["layouts"] = [x for x in S.CFG["layouts"] if x["name"] != name]
        _save()


# ================================================================ more step kinds for keys and routines
STEP_KINDS = {"output", "appvol", "mix", "layout", "bright", "notify", "key", "plugin", "hold"}


def clean_step(t, v):
    v = str(v).strip()[:300]
    if t == "appvol":
        if not re.fullmatch(r".+=\s*\d{1,3}", v):
            raise ValueError("app volume looks like Discord.exe=30")
    if t == "bright":
        try:
            v = str(max(0, min(100, round(float(v)))))
        except ValueError:
            raise ValueError("brightness needs a number from 0 to 100")
    return v


def run_step(t, v):
    if t == "output":
        devs = S.on_com(S.audio_devices)
        d = next((d for d in devs.get("out", []) if v.lower() in d["name"].lower()), None) if isinstance(devs, dict) else None
        if d is None and isinstance(devs, list):
            d = next((d for d in devs if v.lower() in d.get("name", "").lower() and d.get("flow", "out") == "out"), None)
        if not d:
            raise ValueError(f"sound output not found: {v}")
        S.on_com(S.set_audio_device, d["id"])
    elif t == "appvol":
        name, vol = v.rsplit("=", 1)
        S.on_com(S._do, "app_volume", {"name": name.strip(), "value": int(vol)})
    elif t == "mix":
        mix_apply(v)
    elif t == "layout":
        layout_run(v)
    elif t == "bright":
        S.wx.brightness_set(int(v))
    elif t == "notify":
        alert("Phone Deck", v)
    elif t == "key":
        c = next((x for x in S.CFG.get("custom", []) if x["id"] == v or x["name"] == v), None)
        if not c:
            raise ValueError(f"key not found: {v}")
        S.run_custom(c)
    elif t == "plugin":
        p, _, k = v.partition("/")
        plugin_run(p, k)
    elif t == "hold":
        k, _, ms = v.partition(":")
        key_hold(k, True)
        time.sleep(min(10.0, float(ms or 100) / 1000))
        key_hold(k, False)


def key_hold(name, down):
    name = str(name).lower()
    vk = S.VK.get(name) or (ord(name.upper()) if len(name) == 1 and name.isascii() and name.isalnum() else None)
    if vk is None:
        raise ValueError(f"unknown key: {name}")
    S._send([S._key(vk, not down)])


# ================================================================ routines
TRIGGERS = {"app_open", "app_close", "battery_below", "battery_above", "plugged", "unplugged", "time", "phone", "start"}
ROUTINE_LOG = deque(maxlen=30)


def routine_clean(r):
    when = r.get("when") or {}
    t, v = when.get("t"), str(when.get("v", "")).strip()[:80]
    if t not in TRIGGERS:
        raise ValueError("choose when it runs")
    if t in ("battery_below", "battery_above"):
        try:
            v = str(max(1, min(100, int(float(v)))))
        except ValueError:
            raise ValueError("battery needs a number")
    if t == "time" and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
        raise ValueError("time looks like 07:30")
    if t in ("app_open", "app_close") and not v:
        raise ValueError("choose the app")
    c = S.clean_custom({"name": r.get("name") or "Routine", "steps": r.get("steps") or []})
    return {"id": str(r.get("id") or "r" + secrets.token_hex(4))[:20], "name": c["name"], "on": bool(r.get("on", True)),
            "when": {"t": t, "v": v}, "steps": c["steps"]}


def routine_save(r):
    r = routine_clean(r)
    with S.CFG_LOCK:
        lst = [x for x in S.CFG["routines"] if x["id"] != r["id"]]
        if len(lst) >= 40:
            raise ValueError("40 routines is the limit")
        old = next((i for i, x in enumerate(S.CFG["routines"]) if x["id"] == r["id"]), None)
        lst.insert(old if old is not None else len(lst), r)
        S.CFG["routines"] = lst
        _save()
    return r


def routine_remove(rid):
    with S.CFG_LOCK:
        S.CFG["routines"] = [x for x in S.CFG["routines"] if x["id"] != rid]
        _save()


def routine_run(r, why):
    def go():
        try:
            S.run_custom({"steps": r["steps"]})
            ROUTINE_LOG.appendleft({"name": r["name"], "why": why, "t": int(time.time()), "ok": True})
        except Exception as e:
            ROUTINE_LOG.appendleft({"name": r["name"], "why": why, "t": int(time.time()), "ok": False, "error": str(e)})
    threading.Thread(target=go, daemon=True).start()


def _exe_running():
    out = set()
    for p in psutil.process_iter(["name"]):
        try:
            out.add((p.info["name"] or "").lower())
        except Exception:
            pass
    return out


def _app_exe(v):
    a = S.find_app(v)
    e = S.wx.app_exe_of(a) if a else None
    return os.path.basename(e).lower() if e else v.lower() if v.lower().endswith(".exe") else v.lower() + ".exe"


def _routine_loop():
    prev, started, fired_min = None, True, {}
    bat_told = {"low": False, "full": False}
    while True:
        try:
            b = psutil.sensors_battery()
            procs = _exe_running()
            phones = {d["id"] for d in devices() if d.get("online")}
            now = {"bat": round(b.percent) if b else None, "plug": b.power_plugged if b else None,
                   "procs": procs, "phones": phones, "hm": time.strftime("%H:%M")}
            # PC alerts for the phone
            if b and not b.power_plugged and b.percent <= 15 and not bat_told["low"]:
                alert("PC battery low", f"{round(b.percent)}% left. Plug in the charger.")
            if b and b.power_plugged and b.percent >= 100 and not bat_told["full"]:
                alert("PC battery full", "You can unplug the charger.")
            if b:
                bat_told = {"low": not b.power_plugged and b.percent <= 15, "full": b.power_plugged and b.percent >= 100}
            for r in list(S.CFG.get("routines", [])):
                if not r.get("on"):
                    continue
                t, v = r["when"]["t"], r["when"]["v"]
                hit = False
                if t == "start":
                    hit = started
                elif prev is None:
                    hit = False
                elif t in ("app_open", "app_close"):
                    e = _app_exe(v)
                    hit = (e in procs and e not in prev["procs"]) if t == "app_open" else (e not in procs and e in prev["procs"])
                elif t == "battery_below" and now["bat"] is not None and prev["bat"] is not None:
                    hit = now["bat"] < int(v) <= prev["bat"] and not now["plug"]
                elif t == "battery_above" and now["bat"] is not None and prev["bat"] is not None:
                    hit = now["bat"] >= int(v) > prev["bat"]
                elif t == "plugged":
                    hit = now["plug"] is True and prev["plug"] is False
                elif t == "unplugged":
                    hit = now["plug"] is False and prev["plug"] is True
                elif t == "time":
                    hit = now["hm"] == v and fired_min.get(r["id"]) != time.strftime("%Y-%m-%d %H:%M")
                    if hit:
                        fired_min[r["id"]] = time.strftime("%Y-%m-%d %H:%M")
                elif t == "phone":
                    hit = bool(now["phones"] - prev["phones"])
                if hit:
                    routine_run(r, t)
            prev, started = now, False
        except Exception:
            traceback.print_exc()
        time.sleep(2)


# ================================================================ alerts: PC -> phone, phone -> PC
ALERTS = deque(maxlen=50)
_ALERT_N = [0]
_ALERT_LOCK = threading.Lock()


def alert(title, text, kind="pc"):
    with _ALERT_LOCK:
        _ALERT_N[0] += 1
        ALERTS.append({"n": _ALERT_N[0], "title": str(title)[:80], "text": str(text)[:400], "kind": kind, "t": int(time.time())})


def alerts_after(n):
    return [a for a in ALERTS if a["n"] > n], _ALERT_N[0]


_TOAST = r"""
$ErrorActionPreference = 'Stop'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
$x = New-Object Windows.Data.Xml.Dom.XmlDocument
$t = [Security.SecurityElement]::Escape($env:PD_TITLE); $b = [Security.SecurityElement]::Escape($env:PD_TEXT)
$x.LoadXml("<toast><visual><binding template='ToastGeneric'><text>$t</text><text>$b</text></binding></visual></toast>")
$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))
"""


def toast(title, text):
    """A Windows notification. Text goes in through the environment, never into the script."""
    env = {**os.environ, "PD_TITLE": str(title)[:120], "PD_TEXT": str(text)[:500]}
    subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", _TOAST], env=env,
                     creationflags=NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


_PHONE_SEEN = deque(maxlen=200)


def phone_notification(body, dev):
    app = str(body.get("app") or "Phone")[:40]
    title = str(body.get("title") or "")[:120]
    text = str(body.get("text") or "")[:500]
    key = (app, title, text)
    if not (title or text) or key in _PHONE_SEEN:
        return
    _PHONE_SEEN.append(key)
    name = next((d["name"] for d in S.CFG.get("devices", []) if d["id"] == dev), "Phone")
    toast(f"{app} · {name}", (title + "\n" + text).strip())


# ================================================================ plugins
PLUGINS = {}  # name -> {"mod", "keys", "error"}
PLUG_DIR = HERE / "plugins"


def load_plugins():
    PLUGINS.clear()
    if not PLUG_DIR.is_dir():
        return
    for f in sorted(PLUG_DIR.glob("*.py")):
        if f.name.startswith("_"):
            continue
        name = f.stem
        try:
            spec = importlib.util.spec_from_file_location("deckplugin_" + name, f)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            keys = [{"id": str(k["id"])[:40], "name": str(k.get("name", k["id"]))[:40], "icon": str(k.get("icon", ""))[:8]}
                    for k in (mod.keys() if callable(getattr(mod, "keys", None)) else getattr(mod, "KEYS", []))][:40]
            PLUGINS[name] = {"mod": mod, "keys": keys, "error": None, "title": getattr(mod, "NAME", name)}
        except Exception as e:
            PLUGINS[name] = {"mod": None, "keys": [], "error": f"{type(e).__name__}: {e}", "title": name}


def plugins():
    return [{"id": n, "title": p["title"], "keys": p["keys"], "error": p["error"],
             "setup": getattr(p["mod"], "SETUP", None) if p["mod"] else None} for n, p in PLUGINS.items()]


def plugin_run(name, key):
    p = PLUGINS.get(name)
    if not p or not p["mod"]:
        raise ValueError(f"plugin not loaded: {name}")
    r = p["mod"].run(key)
    return r if isinstance(r, str) else None


def plugin_live():
    out = {}
    for n, p in PLUGINS.items():
        f = getattr(p["mod"], "live", None) if p["mod"] else None
        if f:
            try:
                for k, v in (f() or {}).items():
                    out[f"{n}/{k}"] = str(v)[:30]
            except Exception:
                pass
    return out


# ================================================================ updates
REPO = "obay123/phone-deck"
UPD = {"state": "idle", "latest": None, "notes": "", "error": None}


def _ver(s):
    return tuple(int(x) for x in re.findall(r"\d+", str(s))[:3]) or (0,)


def _get(url, limit=80_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": "phone-deck-updater", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("download too big")
    return data


def update_check():
    try:
        rel = json.loads(_get(f"https://api.github.com/repos/{S.CFG.get('update_repo', REPO)}/releases/latest"))
    except urllib.error.HTTPError as e:
        UPD.update(state="none" if e.code == 404 else "error", error=None if e.code == 404 else f"GitHub said {e.code}")
        return UPD
    except Exception as e:
        UPD.update(state="error", error=f"no connection to GitHub ({type(e).__name__})")
        return UPD
    tag = rel.get("tag_name", "")
    UPD.update(latest=tag, notes=(rel.get("body") or "")[:1500], error=None,
               state="new" if _ver(tag) > _ver(VERSION) else "current", assets=[
                   {"name": a["name"], "url": a["browser_download_url"]} for a in rel.get("assets", [])],
               zip=rel.get("zipball_url"))
    return UPD


KEEP = {"config.json", "tls", "old", "plugins", "phone-report.txt", "android"}


def update_install():
    if not WIN:  # the releases are the Windows build: installing one would wipe out the Linux port
        raise ValueError("Updates install on Windows only. On Linux: git pull")
    if UPD.get("state") != "new":
        update_check()
    if UPD.get("state") != "new":
        raise ValueError("no new version")
    data = _get(UPD["zip"])
    z = zipfile.ZipFile(io.BytesIO(data))
    root = z.namelist()[0].split("/")[0] + "/"
    back = HERE / "old" / ("auto-" + VERSION)
    back.mkdir(parents=True, exist_ok=True)
    for f in list(HERE.glob("*.py")) + list(HERE.glob("*.bat")):
        (back / f.name).write_bytes(f.read_bytes())
    for info in z.infolist():
        rel = info.filename[len(root):]
        if not rel or info.is_dir() or rel.split("/")[0] in KEEP or ".." in rel:
            continue
        dest = (HERE / rel).resolve()
        if HERE not in dest.parents:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(z.read(info))
    for a in UPD.get("assets", []):  # the phone app: put it where the phone can fetch it
        if a["name"].lower().endswith(".apk"):
            (S.OUTBOX).mkdir(parents=True, exist_ok=True)
            (S.OUTBOX / a["name"]).write_bytes(_get(a["url"]))
    UPD["state"] = "installed"
    return UPD  # the supervisor restarts the server because the .py files changed


def apk_latest():
    """(version, path) of the newest PhoneDeck-vX.Y.apk the PC has, for the app's own update check."""
    best = (None, None)
    for d in (HERE / "android", S.OUTBOX):
        for f in d.glob("PhoneDeck-v*.apk") if d.is_dir() else []:
            v = f.stem.split("-v")[-1]
            if best[0] is None or _ver(v) > _ver(best[0]):
                best = (v, f)
    return best


# ================================================================ screens (second monitor)
class _DESC(ctypes.Structure):
    _fields_ = [("name", ctypes.c_wchar * 32), ("rc", wt.RECT), ("attached", wt.BOOL), ("rot", ctypes.c_uint),
                ("mon", wt.HMONITOR)]


def _vcall(obj, idx, restype, *args):
    vt = ctypes.cast(ctypes.cast(obj, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))
    types = [type(x) if isinstance(x, ctypes._SimpleCData) else ctypes.c_void_p for x in args]
    return ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *types)(vt[idx])(obj, *args)


def screens():
    """[{i, adapter, output, name, rect (left, top, w, h), main}] as the video capture counts them."""
    out = []
    if not WIN:  # picking a second monitor is Windows only for now
        return out
    try:
        import uuid
        dxgi = ctypes.WinDLL("dxgi")
        iid = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID("770aae78-f26f-4dba-a829-253c83d1b387").bytes_le)
        fac = ctypes.c_void_p()
        if dxgi.CreateDXGIFactory1(ctypes.byref(iid), ctypes.byref(fac)) != 0:
            raise OSError("dxgi")
        a = 0
        while True:
            ad = ctypes.c_void_p()
            if _vcall(fac, 12, ctypes.c_long, ctypes.c_uint(a), ctypes.byref(ad)) != 0:
                break
            o = 0
            while True:
                op = ctypes.c_void_p()
                if _vcall(ad, 7, ctypes.c_long, ctypes.c_uint(o), ctypes.byref(op)) != 0:
                    break
                d = _DESC()
                _vcall(op, 7, ctypes.c_long, ctypes.byref(d))
                if d.attached:
                    r = d.rc
                    out.append({"i": len(out), "adapter": a, "output": o, "name": d.name,
                                "rect": [r.left, r.top, r.right - r.left, r.bottom - r.top], "main": r.left == 0 and r.top == 0})
                _vcall(op, 2, ctypes.c_ulong)
                o += 1
            _vcall(ad, 2, ctypes.c_ulong)
            a += 1
        _vcall(fac, 2, ctypes.c_ulong)
    except Exception:
        out = [{"i": i, "adapter": 0, "output": i, "name": f"Screen {i + 1}",
                "rect": [m[0][0], m[0][1], m[0][2] - m[0][0], m[0][3] - m[0][1]], "main": bool(m[2])}
               for i, m in enumerate(monitors())]
    return out


def screen_pick(i):
    import live
    import wintouch
    sc = screens()
    s = next((x for x in sc if x["i"] == int(i)), None)
    if not s:
        raise ValueError("that screen is gone")
    main = s["main"]
    live.OUTPUT.update(idx=s["output"], adapter=s["adapter"], area=None if main else tuple(s["rect"]),
                       gen=live.OUTPUT.get("gen", 0) + 1, cur=s["i"])
    wintouch.AREA = None if main else tuple(s["rect"])
    return s


# ================================================================ actions from the phone
OWNER_ONLY = {"new_main_key", "update_install", "plugins_reload"}


def do(a, body, dev):
    """Handles the new actions; None when the action is not one of these."""
    if a in OWNER_ONLY and dev != "owner" and not any(d["id"] == dev for d in S.CFG.get("devices", [])):
        return {"ok": False, "error": "not allowed"}
    if a == "clip_paste":
        clip_paste(body.get("id")); return {"ok": True}
    if a == "clip_clear":
        CLIPS.clear(); return {"ok": True}
    if a == "mix_save":
        return {"ok": True, "mix": mix_save(body.get("name"))}
    if a == "mix_apply":
        mix_apply(body.get("name")); return {"ok": True}
    if a == "mix_remove":
        mix_remove(body.get("name")); return {"ok": True}
    if a == "layout_save":
        return {"ok": True, **layout_save(body.get("name"))}
    if a == "layout_run":
        return {"ok": True, **layout_run(body.get("name"))}
    if a == "layout_remove":
        layout_remove(body.get("name")); return {"ok": True}
    if a == "routine_save":
        return {"ok": True, "routine": routine_save(body)}
    if a == "routine_remove":
        routine_remove(body.get("id")); return {"ok": True}
    if a == "routine_toggle":
        with S.CFG_LOCK:
            for r in S.CFG["routines"]:
                if r["id"] == body.get("id"):
                    r["on"] = bool(body.get("on"))
            _save()
        return {"ok": True}
    if a == "routine_run":
        r = next((x for x in S.CFG["routines"] if x["id"] == body.get("id")), None)
        if not r:
            return {"ok": False, "error": "no such routine"}
        routine_run(r, "tap"); return {"ok": True}
    if a == "device_remove":
        remove_device(body.get("id")); return {"ok": True}
    if a == "device_rename":
        with S.CFG_LOCK:
            for d in S.CFG["devices"]:
                if d["id"] == body.get("id"):
                    d["name"] = str(body.get("name") or d["name"]).strip()[:40]
            _save()
        return {"ok": True}
    if a == "new_main_key":
        return {"ok": True, "key": new_main_key()}
    if a == "plugin_run":
        msg = plugin_run(body.get("p"), body.get("k")); return {"ok": True, "msg": msg}
    if a == "plugins_reload":
        load_plugins(); return {"ok": True, "plugins": plugins()}
    if a == "screen_pick":
        s = screen_pick(body.get("i", 0)); return {"ok": True, "screen": s}
    if a == "phone_notify":
        phone_notification(body, dev); return {"ok": True}
    if a == "alert_test":
        alert("Phone Deck", "PC alerts reach this phone."); return {"ok": True}
    if a == "update_check":
        return {"ok": True, "update": {k: v for k, v in update_check().items() if k != "zip"}, "version": VERSION}
    if a == "update_install":
        return {"ok": True, "update": {k: v for k, v in update_install().items() if k != "zip"}}
    if a == "keyhold":
        key_hold(body.get("key"), bool(body.get("down"))); return {"ok": True}
    if a == "pad":  # Xbox controller, when ViGEmBus and vgamepad are installed
        return pad(body)
    if not WIN:  # the smart and sense actions are Windows only for now
        return None
    import smart
    return smart.do(a, body, dev)


def extras():
    import phonemedia
    return {"devices": devices(), "routines": S.CFG.get("routines", []), "layouts": S.CFG.get("layouts", []),
            "mixes": S.CFG.get("mixes", []), "plugins": plugins(), "screens": screens(),
            "screen": __import__("live").OUTPUT.get("cur", 0), "media": phonemedia.status(), "log": list(ROUTINE_LOG),
            "version": VERSION, "update": {k: v for k, v in UPD.items() if k != "zip"}, "pad": pad_ok(), "smart": __import__("smart").info()}


# ================================================================ game pad (Xbox controller through ViGEmBus)
_PAD = {"dev": None, "err": None}


def pad_ok():
    try:
        import vgamepad  # noqa: F401
        return True
    except Exception:
        return False


def pad(body):
    import vgamepad as vg
    if _PAD["dev"] is None:
        _PAD["dev"] = vg.VX360Gamepad()
    g = _PAD["dev"]
    B = vg.XUSB_BUTTON
    names = {"a": B.XUSB_GAMEPAD_A, "b": B.XUSB_GAMEPAD_B, "x": B.XUSB_GAMEPAD_X, "y": B.XUSB_GAMEPAD_Y,
             "lb": B.XUSB_GAMEPAD_LEFT_SHOULDER, "rb": B.XUSB_GAMEPAD_RIGHT_SHOULDER, "start": B.XUSB_GAMEPAD_START,
             "back": B.XUSB_GAMEPAD_BACK, "up": B.XUSB_GAMEPAD_DPAD_UP, "down": B.XUSB_GAMEPAD_DPAD_DOWN,
             "left": B.XUSB_GAMEPAD_DPAD_LEFT, "right": B.XUSB_GAMEPAD_DPAD_RIGHT, "ls": B.XUSB_GAMEPAD_LEFT_THUMB,
             "rs": B.XUSB_GAMEPAD_RIGHT_THUMB, "guide": B.XUSB_GAMEPAD_GUIDE}
    if "btn" in body:
        b = names.get(body["btn"])
        if b is None:
            return {"ok": False, "error": "unknown button"}
        (g.press_button if body.get("down") else g.release_button)(button=b)
    if "lx" in body:
        g.left_joystick_float(x_value_float=float(body["lx"]), y_value_float=float(body.get("ly", 0)))
    if "rx" in body:
        g.right_joystick_float(x_value_float=float(body["rx"]), y_value_float=float(body.get("ry", 0)))
    if "lt" in body:
        g.left_trigger_float(value_float=float(body["lt"]))
    if "rt" in body:
        g.right_trigger_float(value_float=float(body["rt"]))
    g.update()
    return {"ok": True}
