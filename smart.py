"""Phone Deck smart features:
- Walk-away lock: the PC locks itself when your phone is gone and nobody uses the PC.
- Flip to mute: phone face down mutes the mic and pauses music; face up brings both back.
- Snap to PC: a photo from the phone lands in the PC clipboard (Ctrl+V anywhere).
- Paper to text: the text in a photo (English or Arabic, read offline by Windows) lands in the PC clipboard.
- Gesture keys: the shapes you draw on the phone, and which key each one runs.
- Desk knock: 2, 3 or 4 knocks on the desk next to the phone, and which key each runs.
- Busy light: is a mic or camera in use right now (a call), so the phone can glow red or green for the room.
- Room light sync: the phone's light sensor sets the laptop brightness, and dark mode in a dark room.
- Behind-you alert: the phone saw someone behind you (faces found on the phone); hide the windows or lock.
- Walk-away hand-off: music pauses when you leave with the phone and plays again when you are back; or take it with you.
features.py calls init() once and passes unknown actions to do()."""
import ctypes
import ctypes.wintypes as wt
import io
import struct
from pathlib import Path
import threading
import time

S = F = None  # the server and features modules
_FLIP = {"down": False, "muted": False, "paused": False}
_AWAY = {"armed": False, "locked": False}
SHAPES = ("right", "left", "up", "down", "v", "caret", "z", "l", "check", "circle")


def init(server, feats):
    global S, F
    S, F = server, feats
    import senses
    senses.init(server, feats)
    threading.Thread(target=_away_loop, daemon=True, name="away").start()


def _cfg():
    return S.CFG.setdefault("smart", {})


def info():
    c = _cfg()
    return {"away": c.get("away", {}), "gestures": c.get("gestures", {}), "flipped": _FLIP["down"],
            "locked_away": _AWAY["locked"], "knocks": c.get("knocks", KNOCKS), "room": c.get("room", {})}


# ---------------------------------------------------------------- room light sync: the phone's light sensor sets the PC
_ROOM = {"set": None, "at": 0, "hold": 0, "dark": None, "since": 0, "lux": None}


def room_set(body):
    c = {"on": bool(body.get("on")), "dark": bool(body.get("dark")), "offset": max(-30, min(30, int(body.get("offset") or 0)))}
    with S.CFG_LOCK:
        _cfg()["room"] = c
        F._save()
    _ROOM.update(set=None, hold=0)
    return {"ok": True, "room": c}


def _bright_for(lux, offset):
    import math
    return max(10, min(100, round(20 + 25 * math.log10(max(0.0, lux) + 1) + offset)))  # dark 20 %, room 60 %, daylight 100 %


def _theme(dark):
    import winreg
    k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize", 0, winreg.KEY_SET_VALUE)
    with k:
        for n in ("AppsUseLightTheme", "SystemUsesLightTheme"):
            winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, 0 if dark else 1)
    res = ctypes.c_size_t()  # tell open windows the theme changed
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 0x0002, 300, ctypes.byref(res))


def room(lux):
    c = _cfg().get("room") or {}
    lux = max(0.0, float(lux))
    _ROOM["lux"] = lux
    if not c.get("on"):
        return {"ok": True, "lux": lux, "off": True}
    now, out = time.time(), {"ok": True, "lux": lux}
    want = _bright_for(lux, c.get("offset", 0))
    cur = S.on_com(S.wx.brightness_get)
    if _ROOM["set"] is not None and cur is not None and abs(cur - _ROOM["set"]) > 3:
        _ROOM["hold"] = now + 20 * 60  # you moved the brightness yourself: leave it alone for 20 minutes
        _ROOM["set"] = cur
        print(time.strftime("%H:%M:%S") + f"  room light: you set {cur} %, pausing for 20 min", flush=True)
    if now < _ROOM["hold"]:
        out["paused"] = int(_ROOM["hold"] - now)
    elif cur is None or abs(want - cur) >= 5 and now - _ROOM["at"] > 4:
        if S.on_com(S.wx.brightness_set, want):
            _ROOM.update(set=want, at=now)
            print(time.strftime("%H:%M:%S") + f"  room light: {lux:.0f} lux -> brightness {want} %", flush=True)
    out["brightness"] = _ROOM["set"] if _ROOM["set"] is not None else cur
    if c.get("dark"):  # dark room for half a minute: dark mode; bright again for half a minute: light mode
        d = True if lux < 15 else False if lux > 60 else _ROOM["dark"]
        if d is not None and d != _ROOM["dark"]:
            if _ROOM.get("want") != d:
                _ROOM.update(want=d, since=now)
            elif now - _ROOM["since"] > 30:
                _theme(d)
                _ROOM["dark"] = d
                print(time.strftime("%H:%M:%S") + f"  room light: {'dark' if d else 'light'} mode", flush=True)
        out["darkmode"] = _ROOM["dark"]
    return out


# ---------------------------------------------------------------- desk knock: which key 2, 3 and 4 knocks run
KNOCKS = {"2": "play", "3": "lock"}


def knocks_set(body):
    k = body.get("knocks")
    if not isinstance(k, dict):
        return {"ok": False, "error": "no knocks"}
    clean = {n: str(v)[:200] for n, v in k.items() if n in ("2", "3", "4") and v}
    with S.CFG_LOCK:
        _cfg()["knocks"] = clean
        F._save()
    return {"ok": True, "knocks": clean}


# ---------------------------------------------------------------- walk-away lock
class _LastInput(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


def idle_secs():
    li = _LastInput(ctypes.sizeof(_LastInput))
    if not ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li)):
        return 0
    return ((ctypes.windll.kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000


def _last_seen(dev):
    if dev == "owner":  # a browser with the QR code: any of them
        return max([t for k, (t, _, _) in list(F.SEEN.items()) if k.startswith("owner:")] or [0])
    return F.SEEN.get(dev, (0,))[0]


def _away_loop():
    while True:
        time.sleep(3)
        try:
            c = _cfg().get("away") or {}
            lock_on, music_on = c.get("on"), c.get("music")
            if not (lock_on or music_on) or not c.get("dev"):
                _AWAY["armed"] = False
                continue
            after = max(20, int(c.get("after", 60)))
            gone = time.time() - _last_seen(c["dev"])
            if gone < 12:  # the phone is here
                if _AWAY["locked"]:
                    _AWAY["locked"] = False
                    F.alert("Welcome back", "The PC locked itself at " + _AWAY.get("at", "") + " while you were away.", "pc")
                if _AWAY.get("paused") and idle_secs() < 5:  # back AND using the PC again: the music goes on
                    _AWAY["paused"] = False
                    if not (S.media_info() or {}).get("playing"):
                        S.media_cmd("play")
                    print(time.strftime("%H:%M:%S") + "  Walk-away hand-off: you are back, music playing again", flush=True)
                _AWAY["armed"] = True
                continue
            # act only when the phone is gone AND nobody touched the PC's mouse or keyboard for as long
            if _AWAY["armed"] and gone >= after and idle_secs() >= after:
                _AWAY.update(armed=False, at=time.strftime("%H:%M"))
                if music_on:
                    m = S.media_info() or {}
                    if m.get("playing") and S.media_cmd("play"):
                        _AWAY.update(paused=True, song=m)
                        print(time.strftime("%H:%M:%S") + f"  Walk-away hand-off: paused {m.get('title')}", flush=True)
                if lock_on:
                    _AWAY["locked"] = True
                    ctypes.windll.user32.LockWorkStation()
                    print(time.strftime("%H:%M:%S") + "  Walk-away lock: the phone left, the PC is locked", flush=True)
        except Exception as e:
            print("  walk-away lock:", e, flush=True)


def away_set(body, dev):
    if not dev:
        return {"ok": False, "error": "unknown phone"}
    with S.CFG_LOCK:
        old = _cfg().get("away") or {}
        _cfg()["away"] = {"on": bool(body.get("on", old.get("on"))), "music": bool(body.get("music", old.get("music"))), "dev": dev,
                          "after": max(20, min(1800, int(body.get("after", old.get("after", 60)))))}
        F._save()
    _AWAY["armed"] = True
    return {"ok": True, "away": _cfg()["away"]}


_BEHIND = {"at": 0}


def behind(body):
    """Behind-you alert: the phone saw a second face. Hide the windows, lock, or only warn."""
    what = body.get("do") if body.get("do") in ("hide", "lock", "warn") else "hide"
    if time.time() - _BEHIND["at"] < 15:
        return {"ok": True, "skipped": True}
    _BEHIND["at"] = time.time()
    if what == "hide":
        S.press_combo("win+m")  # every window down to the taskbar
    elif what == "lock":
        ctypes.windll.user32.LockWorkStation()
    print(time.strftime("%H:%M:%S") + f"  behind-you alert: {int(body.get('faces') or 0)} faces, {what}", flush=True)
    return {"ok": True, "did": what}


def take():
    """Leaving on purpose: pause the PC music and give the phone the song, to go on there."""
    m = S.media_info() or {}
    if not m.get("title"):
        return {"ok": False, "error": "Nothing is playing on the PC"}
    if m.get("playing"):
        S.media_cmd("play")
        _AWAY.update(paused=True, song=m)
    print(time.strftime("%H:%M:%S") + f"  take the music: {m.get('title')} at {int(m.get('position') or 0)} s", flush=True)
    return {"ok": True, "title": m.get("title"), "artist": m.get("artist"), "position": m.get("position") or 0}


# ---------------------------------------------------------------- flip to mute
def flip(down):
    down = bool(down)
    if down == _FLIP["down"]:
        return {"ok": True, **_FLIP}
    m = None
    try:
        m = S.on_com(S.mic_ev)
    except Exception:
        pass
    if down:
        try:
            if m is not None and not S.on_com(m.GetMute):
                S.on_com(m.SetMute, 1, None)
                _FLIP["muted"] = True
        except Exception:
            pass
        try:
            if (S.media_info() or {}).get("playing") and S.media_cmd("play"):
                _FLIP["paused"] = True
        except Exception:
            pass
    else:
        if _FLIP["muted"] and m is not None:
            try:
                S.on_com(m.SetMute, 0, None)
            except Exception:
                pass
        if _FLIP["paused"]:
            try:
                if not (S.media_info() or {}).get("playing"):
                    S.media_cmd("play")
            except Exception:
                pass
        _FLIP.update(muted=False, paused=False)
    _FLIP["down"] = down
    print(time.strftime("%H:%M:%S") + f"  flip {'down' if down else 'up'}: mic muted {_FLIP['muted']}, music paused {_FLIP['paused']}", flush=True)
    return {"ok": True, **_FLIP}


# ---------------------------------------------------------------- snap to PC: image -> clipboard
def _clip_image(path):
    from PIL import Image
    img = Image.open(path)
    try:
        from PIL import ImageOps
        img = ImageOps.exif_transpose(img)  # phone photos are often stored sideways
    except Exception:
        pass
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "BMP")
    dib = buf.getvalue()[14:]  # CF_DIB = the bitmap without its file header
    # the same photo also as a file, so the desktop and folders paste the .jpg (they only take files)
    drop = struct.pack("<IiiII", 20, 0, 0, 0, 1) + (str(Path(path)) + "\0\0").encode("utf-16-le")
    k, u = ctypes.windll.kernel32, ctypes.windll.user32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.argtypes = [wt.UINT, ctypes.c_void_p]
    u.SetClipboardData.restype = ctypes.c_void_p
    u.RegisterClipboardFormatW.restype = wt.UINT

    def mem(data):
        h = k.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
        ctypes.memmove(k.GlobalLock(h), data, len(data))
        k.GlobalUnlock(h)
        return h

    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("the PC clipboard is busy, try again")
    try:
        u.EmptyClipboard()
        if not u.SetClipboardData(8, mem(dib)):  # CF_DIB: the picture, for Paint, Word, Discord...
            raise RuntimeError("could not fill the clipboard")
        u.SetClipboardData(15, mem(drop))  # CF_HDROP: the file, for the desktop and folders
        u.SetClipboardData(u.RegisterClipboardFormatW("Preferred DropEffect"), mem(struct.pack("<I", 1)))  # copy, not move
    finally:
        u.CloseClipboard()
    return img.size


def snap(body):
    name = S.safe_name(body.get("name") or "")
    path = (S.UPLOADS / name).resolve()
    if path.parent != S.UPLOADS.resolve() or not path.is_file():
        return {"ok": False, "error": "photo not found on the PC"}
    w, h = _clip_image(path)
    print(time.strftime("%H:%M:%S") + f"  snap: {name} {w}x{h} in the clipboard", flush=True)
    if body.get("paste"):
        time.sleep(0.1)
        S.press_combo("ctrl+v")
    return {"ok": True, "size": [w, h], "file": name}


# ---------------------------------------------------------------- paper to text: photo -> text in the clipboard
def _clip_text(text):
    """Straight into the clipboard as Unicode (Arabic stays Arabic)."""
    data = (text.replace("\r\n", "\n").replace("\n", "\r\n") + "\0").encode("utf-16-le")
    k, u = ctypes.windll.kernel32, ctypes.windll.user32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.argtypes = [wt.UINT, ctypes.c_void_p]
    u.SetClipboardData.restype = ctypes.c_void_p
    for _ in range(10):
        if u.OpenClipboard(None):
            break
        time.sleep(0.05)
    else:
        raise RuntimeError("the PC clipboard is busy, try again")
    try:
        u.EmptyClipboard()
        h = k.GlobalAlloc(0x0002, len(data))
        ctypes.memmove(k.GlobalLock(h), data, len(data))
        k.GlobalUnlock(h)
        if not u.SetClipboardData(13, h):  # CF_UNICODETEXT
            raise RuntimeError("could not fill the clipboard")
    finally:
        u.CloseClipboard()


def ocr(body):
    import json
    import subprocess
    name = S.safe_name(body.get("name") or "")
    path = (S.UPLOADS / name).resolve()
    if path.parent != S.UPLOADS.resolve() or not path.is_file():
        return {"ok": False, "error": "photo not found on the PC"}
    lang = body.get("lang") if body.get("lang") in ("en-US", "ar-SA") else "auto"
    t0 = time.time()
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("ocr.ps1")),
                        "-Path", str(path), "-Lang", lang], capture_output=True, timeout=60, creationflags=0x08000000)
    try:
        out = json.loads(r.stdout.decode("utf-8-sig").strip() or "{}")
    except ValueError:
        out = {}
    text = (out.get("text") or "").strip()
    print(time.strftime("%H:%M:%S") + f"  paper to text: {name}, {len(text)} letters, {out.get('lang')}, {time.time() - t0:.1f} s"
          + ("" if r.returncode == 0 else "  error: " + r.stderr.decode("utf-8", "replace")[-200:]), flush=True)
    try:
        path.unlink()  # the photo was only needed for reading
    except OSError:
        pass
    if not text:
        return {"ok": False, "error": "No text found. Hold the phone straight over the page, with good light"}
    _clip_text(text)
    if body.get("paste"):
        time.sleep(0.1)
        S.press_combo("ctrl+v")
    return {"ok": True, "text": text, "lang": out.get("lang")}


# ---------------------------------------------------------------- busy light: is the mic or camera in use right now?
_BUSY = {"mode": "auto", "until": 0, "t": 0, "use": None}
_CAM_KEY = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"


def _app_name(key):
    n = key.replace("#", "\\").rsplit("\\", 1)[-1]
    if n.lower().endswith(".exe"):
        return n[:-4]
    return n.split("_")[0].split(".")[-1]  # a store app: OpenAI.ChatGPT-Desktop_2p2… -> ChatGPT-Desktop


def _capture_apps():
    """Programs recording from any microphone this moment (their audio session is active)."""
    import os
    import psutil
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioSessionManager2, IAudioSessionControl2
    out, me = [], os.getpid()
    col = AudioUtilities.GetDeviceEnumerator().EnumAudioEndpoints(1, 1)  # capture devices, active ones
    for i in range(col.GetCount()):
        mgr = col.Item(i).Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None).QueryInterface(IAudioSessionManager2)
        en = mgr.GetSessionEnumerator()
        for j in range(en.GetCount()):
            c = en.GetSession(j).QueryInterface(IAudioSessionControl2)
            pid = c.GetProcessId()
            if c.GetState() != 1 or not pid or pid == me:
                continue
            try:
                n = psutil.Process(pid).name()
            except Exception:
                continue
            n = n[:-4] if n.lower().endswith(".exe") else n
            if n not in out:
                out.append(n)
    return out


def in_use():
    """{"mic": [apps], "camera": [apps]} using them this moment. Windows writes LastUsedTimeStop = 0 while in use."""
    import winreg
    if time.time() - _BUSY["t"] < 1.5 and _BUSY["use"] is not None:
        return _BUSY["use"]
    out = {"mic": [], "camera": []}
    for dev, what in (("microphone", "mic"), ("webcam", "camera")):
        def walk(path):
            try:
                k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
            except OSError:
                return
            with k:
                i = 0
                while True:
                    try:
                        sub = winreg.EnumKey(k, i)
                    except OSError:
                        break
                    i += 1
                    if sub == "NonPackaged":
                        walk(path + "\\" + sub)
                        continue
                    try:
                        with winreg.OpenKey(k, sub) as s:
                            start = winreg.QueryValueEx(s, "LastUsedTimeStart")[0]
                            stop = winreg.QueryValueEx(s, "LastUsedTimeStop")[0]
                        if start and not stop:
                            n = _app_name(sub)
                            if n not in out[what]:
                                out[what].append(n)
                    except OSError:
                        pass
        walk(_CAM_KEY + "\\" + dev)
    try:  # Windows does not log every program above, so also: who has a mic open right now
        for n in S.on_com(_capture_apps):
            if n not in out["mic"]:
                out["mic"].append(n)
    except Exception as e:
        print("  busy light:", e, flush=True)
    _BUSY.update(t=time.time(), use=out)
    return out


def busy(body=None):
    body = body or {}
    if "mode" in body:  # the phone set it by hand: busy or free for a while, or back to auto
        m = body["mode"] if body["mode"] in ("auto", "busy", "free") else "auto"
        mins = max(0, min(600, int(body.get("mins") or 0)))
        _BUSY.update(mode=m, until=time.time() + mins * 60 if m != "auto" and mins else 0)
    if _BUSY["mode"] != "auto" and _BUSY["until"] and time.time() > _BUSY["until"]:
        _BUSY.update(mode="auto", until=0)
    u = in_use()
    state = ("busy" if _BUSY["mode"] == "busy" else "free" if _BUSY["mode"] == "free"
             else "camera" if u["camera"] else "call" if u["mic"] else "free")
    return {"ok": True, "state": state, "mode": _BUSY["mode"], "until": _BUSY["until"], **u}


# ---------------------------------------------------------------- gesture keys
def gestures_set(body):
    g = body.get("gestures")
    if not isinstance(g, dict):
        return {"ok": False, "error": "no gestures"}
    clean = {k: str(v)[:200] for k, v in g.items() if k in SHAPES and v}
    with S.CFG_LOCK:
        _cfg()["gestures"] = clean
        F._save()
    return {"ok": True, "gestures": clean}


def do(a, body, dev):
    if a == "away_set":
        return away_set(body, dev)
    if a == "flip":
        return flip(body.get("down"))
    if a == "snap":
        return snap(body)
    if a == "gestures_set":
        return gestures_set(body)
    if a == "ocr":
        return ocr(body)
    if a == "busy":
        return busy(body)
    if a == "behind":
        return behind(body)
    if a == "take":
        return take()
    if a == "room_set":
        return room_set(body)
    if a == "room":  # the phone's light sensor, every few seconds
        return room(body.get("lux", 0))
    if a == "knocks_set":
        return knocks_set(body)
    if a == "knock":  # the phone heard knocks and ran a key: one line in the log
        print(time.strftime("%H:%M:%S") + f"  desk knock: {body.get('n')} knocks -> {str(body.get('key', ''))[:60]}", flush=True)
        return {"ok": True}
    if a == "smart":
        return {"ok": True, **info()}
    if a == "smart_log":  # what the phone did, step by step, for finding problems
        print(time.strftime("%H:%M:%S") + "  phone: " + str(body.get("m", ""))[:300], flush=True)
        return {"ok": True}
    import senses
    return senses.do(a, body, dev)
