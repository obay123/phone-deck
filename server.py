"""Phone Deck - PC server.

Run:  python server.py
Then open the printed URL on your phone (same Wi-Fi), or scan the QR code.
"""
import sys
sys.coinit_flags = 0  # COM in multithreaded mode (MTA) - must be set before comtypes is imported
import asyncio
import ctypes
import gc
import ctypes.wintypes as wt
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

import psutil

import winextras as wx
import live
import wintouch
import features
import phonemedia

wintouch.dpi_aware()

HERE = Path(__file__).resolve().parent
WEB = HERE / "web"
CONFIG_PATH = HERE / "config.json"
# The deck folder can live inside or next to the "system" folder
_BAT_PLACES = [HERE.parent / "start-system.bat", HERE.parent / "system" / "start-system.bat",
               Path.home() / "Desktop" / "system" / "start-system.bat"]
SYSTEM_BAT = next((b for b in _BAT_PLACES if b.exists()), _BAT_PLACES[-1])

DEFAULT_APPS = [
    {"name": "Brave", "icon": "🦁", "cmd": "start \"\" brave"},
    {"name": "VS Code", "icon": "💻", "cmd": "start \"\" code"},
    {"name": "Explorer", "icon": "📁", "cmd": "start \"\" explorer"},
    {"name": "Warp", "icon": "⌨️", "cmd": "start \"\" \"%LOCALAPPDATA%\\Programs\\Warp\\warp.exe\""},
    {"name": "Task Manager", "icon": "📊", "cmd": "start \"\" taskmgr"},
    {"name": "Settings", "icon": "⚙️", "cmd": "start \"\" ms-settings:"},
    {"name": "Notepad", "icon": "📝", "cmd": "start \"\" notepad"},
    {"name": "Calculator", "icon": "🧮", "cmd": "start \"\" calc"},
    {"name": "YouTube Music", "icon": "🎵", "cmd": "start \"\" https://music.youtube.com"},
]

# Processes we never kill from the phone
PROTECTED = {"csrss.exe", "wininit.exe", "winlogon.exe", "lsass.exe", "services.exe",
             "smss.exe", "system", "dwm.exe", "svchost.exe", "fontdrvhost.exe"}


# ---------------------------------------------------------------- config
def load_config():
    cfg = {}
    if CONFIG_PATH.exists():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except Exception:
            cfg = {}
    changed = False
    if not cfg.get("key"):
        cfg["key"] = secrets.token_urlsafe(8); changed = True
    if not cfg.get("id"):
        cfg["id"] = secrets.token_hex(6); changed = True
    if not cfg.get("port"):
        cfg["port"] = 8765; changed = True
    if "apps" not in cfg:
        cfg["apps"] = DEFAULT_APPS; changed = True
    # VS Code was a default but is not on every PC: use Cursor when only that one is installed
    old = next((a for a in cfg["apps"] if a["name"] == "VS Code" and not wx.app_exe(a["cmd"])), None)
    cursor = wx.app_exe("cursor") or os.path.expandvars(r"%LOCALAPPDATA%\Programs\cursor\Cursor.exe")
    if old and os.path.isfile(cursor) and not any(a["name"] == "Cursor" for a in cfg["apps"]):
        old.update(name="Cursor", cmd=f'start "" "{cursor}"')
        if cfg.get("deck"):
            cfg["deck"] = ["app:Cursor" if x == "app:VS Code" else x for x in cfg["deck"]]
        changed = True
    if changed:
        save_config(cfg)
    return cfg


def save_config(cfg):
    tmp = CONFIG_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, CONFIG_PATH)  # never leaves a half-written file


CFG = load_config()
CFG_LOCK = threading.Lock()


# ---------------------------------------------------------------- input (SendInput)
user32 = ctypes.WinDLL("user32", use_last_error=True)
user32.GetForegroundWindow.restype = ctypes.c_void_p
ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ULONG_PTR)]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [("uMsg", wt.DWORD), ("wParamL", wt.WORD), ("wParamH", wt.WORD)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _INPUTUNION)]


INPUT_MOUSE, INPUT_KEYBOARD = 0, 1
KEYUP, UNICODE, EXTENDED = 0x2, 0x4, 0x1
M_MOVE, M_LDOWN, M_LUP, M_RDOWN, M_RUP, M_WHEEL = 0x1, 0x2, 0x4, 0x8, 0x10, 0x800

VK = {
    "ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B, "tab": 0x09, "enter": 0x0D,
    "esc": 0x1B, "space": 0x20, "back": 0x08, "del": 0x2E, "left": 0x25, "up": 0x26,
    "right": 0x27, "down": 0x28, "home": 0x24, "end": 0x23, "pgup": 0x21, "pgdn": 0x22,
    "prtsc": 0x2C, "comma": 0xBC, "period": 0xBE, "slash": 0xBF, "minus": 0xBD, "equals": 0xBB, "backquote": 0xC0,
    **{f"f{n}": 0x6F + n for n in range(1, 13)},
    "play": 0xB3, "next": 0xB0, "prev": 0xB1, "stop": 0xB2,
    "volmute": 0xAD, "voldown": 0xAE, "volup": 0xAF,
}
EXTENDED_VKS = {0x25, 0x26, 0x27, 0x28, 0x24, 0x23, 0x21, 0x22, 0x2E, 0x5B,
                0xB3, 0xB0, 0xB1, 0xB2, 0xAD, 0xAE, 0xAF}


def _send(inputs):
    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))


def _key(vk, up=False):
    flags = (KEYUP if up else 0) | (EXTENDED if vk in EXTENDED_VKS else 0)
    return INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags)))


def press_combo(combo):
    """combo like 'ctrl+shift+esc' or 'win+d' or single letter 'a'."""
    vks = []
    for part in combo.lower().split("+"):
        part = part.strip()
        if part in VK:
            vks.append(VK[part])
        elif len(part) == 1:
            vks.append(ord(part.upper()))
        else:
            raise ValueError(f"unknown key: {part}")
    _send([_key(v) for v in vks] + [_key(v, True) for v in reversed(vks)])


def type_text(text):
    inputs = []
    for ch in text:
        if ch == "\n":
            inputs += [_key(VK["enter"]), _key(VK["enter"], True)]
            continue
        for unit in _utf16(ch):
            inputs.append(INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=KEYBDINPUT(wVk=0, wScan=unit, dwFlags=UNICODE))))
            inputs.append(INPUT(type=INPUT_KEYBOARD, u=_INPUTUNION(ki=KEYBDINPUT(wVk=0, wScan=unit, dwFlags=UNICODE | KEYUP))))
    if inputs:
        _send(inputs)


def _utf16(ch):
    b = ch.encode("utf-16-le")
    return [int.from_bytes(b[i:i + 2], "little") for i in range(0, len(b), 2)]


def mouse(dx=0, dy=0, flags=M_MOVE, data=0):
    _send([INPUT(type=INPUT_MOUSE, u=_INPUTUNION(mi=MOUSEINPUT(dx=int(dx), dy=int(dy), mouseData=ctypes.c_ulong(int(data) & 0xFFFFFFFF).value, dwFlags=flags)))])


# ---------------------------------------------------------------- audio
def _com():
    import comtypes
    try:
        comtypes.CoInitializeEx(0)  # COINIT_MULTITHREADED
    except OSError:
        pass


_DEV_NAMES = {}


def default_dev(flow):
    """Default sound device, 0 = output, 1 = microphone. (pycaw's GetSpeakers reads every property: slow)"""
    from pycaw.pycaw import AudioUtilities
    try:
        return AudioUtilities.GetDeviceEnumerator().GetDefaultAudioEndpoint(flow, 1)
    except OSError:
        return None


def dev_name(dev):
    from pycaw.pycaw import AudioUtilities
    did = dev.GetId()
    if did not in _DEV_NAMES:
        _DEV_NAMES[did] = AudioUtilities.CreateDevice(dev).FriendlyName
    return _DEV_NAMES[did]


def _endpoint(dev):
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import IAudioEndpointVolume
    return ctypes.cast(dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None), ctypes.POINTER(IAudioEndpointVolume))


def speaker_ev():
    dev = default_dev(0)
    if dev is None:
        raise ValueError("no sound output found")
    return _endpoint(dev)


def mic_ev():
    dev = default_dev(1)
    return None if dev is None else _endpoint(dev)


def audio_state():
    _com()
    out = {"volume": None, "muted": None, "mic_muted": None, "device": None}
    try:
        dev = default_dev(0)
        if dev is not None:
            ev = _endpoint(dev)
            out["device"] = dev_name(dev)
            out["volume"] = round(ev.GetMasterVolumeLevelScalar() * 100)
            out["muted"] = bool(ev.GetMute())
    except Exception as e:
        out["audio_error"] = str(e)
    try:
        m = mic_ev()
        if m is not None:
            out["mic_muted"] = bool(m.GetMute())
    except Exception as e:
        out["mic_error"] = str(e)
    return out


def _app_sessions():
    """[(process name, SimpleAudioVolume, state)] for every program with sound."""
    from pycaw.pycaw import AudioUtilities
    for s in AudioUtilities.GetAllSessions():
        try:
            if s.Process:
                yield s.Process.name(), s.SimpleAudioVolume, int(s.State)
        except Exception:
            continue


def mixer_state():
    apps = {}
    for name, vol, state in _app_sessions():
        if state == 2:  # expired
            continue
        d = apps.setdefault(name, {"name": name, "volume": 0, "muted": True, "active": False})
        d["volume"] = max(d["volume"], round(vol.GetMasterVolume() * 100))
        d["muted"] = d["muted"] and bool(vol.GetMute())
        d["active"] = d["active"] or state == 1
    return sorted(apps.values(), key=lambda d: (not d["active"], d["name"].lower()))


# All COM / WinRT work runs on ONE thread that never exits (COM objects crash
# Python if their thread ends while they are still alive).
_COM_POOL = None


def on_com(fn, *a, **kw):
    global _COM_POOL
    if _COM_POOL is None:
        _COM_POOL = ThreadPoolExecutor(1, thread_name_prefix="com", initializer=_com)
    def run():
        try:
            return fn(*a, **kw)
        finally:
            gc.collect()  # free COM objects here, on their own thread
    return _COM_POOL.submit(run).result(timeout=10)


# WinRT media API needs an MTA thread (no comtypes STA init) - its own worker.
_RT_POOL = ThreadPoolExecutor(1, thread_name_prefix="winrt")


def on_rt(fn, *a, **kw):
    return _RT_POOL.submit(fn, *a, **kw).result(timeout=10)


# ---------------------------------------------------------------- media (now playing)
def _run_async(coro):
    return asyncio.run(coro)


PLAYER = {"id": None}  # player picked on the phone; None = whatever Windows thinks is current


async def _media_session():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MM
    mgr = await MM.request_async()
    if PLAYER["id"]:
        for x in mgr.get_sessions():
            if x.source_app_user_model_id == PLAYER["id"]:
                return x
        PLAYER["id"] = None  # it was closed
    return mgr.get_current_session()


async def _players():
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as MM
    mgr = await MM.request_async()
    cur = await _media_session()
    cur = cur.source_app_user_model_id if cur else None
    out, seen = [], set()
    for x in mgr.get_sessions():
        pid = x.source_app_user_model_id
        if pid in seen:
            continue
        seen.add(pid)
        title = ""
        try:
            title = (await x.try_get_media_properties_async()).title
        except Exception:
            pass
        out.append({"id": pid, "title": title, "on": pid == cur,
                    "playing": int(x.get_playback_info().playback_status) == 4})
    return out


async def _media_info():
    s = await _media_session()
    if not s:
        return None
    p = await s.try_get_media_properties_async()
    pb = s.get_playback_info()
    tl = s.get_timeline_properties()

    def secs(v):
        try:
            return v.total_seconds()
        except Exception:
            try:
                return v.duration / 10_000_000
            except Exception:
                return 0

    status = int(pb.playback_status)
    pos = secs(tl.position)
    # Position is only updated by the app now and then; extrapolate while playing.
    try:
        last = tl.last_updated_time.timestamp()
        if status == 4 and last > 0:
            pos += max(0, time.time() - last)
    except Exception:
        pass
    dur = secs(tl.end_time)
    return {
        "title": p.title, "artist": p.artist, "album": p.album_title,
        "app": s.source_app_user_model_id, "playing": status == 4,
        "position": min(pos, dur) if dur else pos, "duration": dur,
    }


async def _media_art():
    from winrt.windows.storage.streams import Buffer, InputStreamOptions
    s = await _media_session()
    if not s:
        return None
    p = await s.try_get_media_properties_async()
    if not p.thumbnail:
        return None
    st = await p.thumbnail.open_read_async()
    try:
        size = min(int(st.size), 4_000_000)
        if not size:
            return None
        buf = await st.read_async(Buffer(size), size, InputStreamOptions.READ_AHEAD)
        return bytes(memoryview(buf)), (st.content_type or "image/jpeg")
    finally:
        st.close()


async def _media_cmd(cmd, value=None):
    s = await _media_session()
    if not s:
        return False
    if cmd == "play":
        return await s.try_toggle_play_pause_async()
    if cmd == "next":
        return await s.try_skip_next_async()
    if cmd == "prev":
        return await s.try_skip_previous_async()
    if cmd == "seek":
        return await s.try_change_playback_position_async(int(float(value) * 10_000_000))
    return False


def media_art():
    try:
        return on_rt(_run_async, _media_art())
    except Exception:
        return None


def media_info():
    try:
        return on_rt(_run_async, _media_info())
    except Exception as e:
        return {"error": str(e)}


def media_cmd(cmd, value=None):
    try:
        if on_rt(_run_async, _media_cmd(cmd, value)):
            return True
    except Exception:
        pass
    if cmd in ("play", "next", "prev"):  # fallback: media keys
        press_combo(cmd)
        return True
    return False


# ---------------------------------------------------------------- windows / tasks
EnumWindowsProc = ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)


def list_windows():
    wins = []

    def cb(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        if user32.GetWindow(hwnd, 4):  # GW_OWNER -> skip owned popups
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        if n == 0:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        pid = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        title = buf.value
        if title in ("Program Manager", "Windows Input Experience"):
            return True
        cloaked = ctypes.c_int(0)  # hidden UWP / other-desktop windows
        ctypes.windll.dwmapi.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value:
            return True
        wins.append((hwnd, pid.value, title))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    me = os.getpid()
    out = []
    for hwnd, pid, title in wins:
        if pid == me:
            continue
        try:
            p = psutil.Process(pid)
            name = p.name()
            mem = p.memory_info().rss
        except Exception:
            continue
        if name.lower() in ("textinputhost.exe", "applicationframehost.exe", "shellexperiencehost.exe",
                            "searchhost.exe", "startmenuexperiencehost.exe", "systemsettings.exe") and not title.strip():
            continue
        out.append({"hwnd": int(hwnd), "pid": pid, "name": name, "title": title, "mem_mb": round(mem / 1048576)})
    return out


def top_processes(n=15):
    procs = {}
    for p in psutil.process_iter(["name", "memory_info"]):
        try:
            name = p.info["name"] or "?"
            mem = p.info["memory_info"].rss if p.info["memory_info"] else 0
        except Exception:
            continue
        d = procs.setdefault(name, {"name": name, "count": 0, "mem_mb": 0})
        d["count"] += 1
        d["mem_mb"] += mem / 1048576
    lst = sorted(procs.values(), key=lambda x: -x["mem_mb"])[:n]
    for d in lst:
        d["mem_mb"] = round(d["mem_mb"])
    return lst


def end_task(pid=None, name=None):
    killed = 0
    targets = []
    if pid:
        try:
            targets = [psutil.Process(int(pid))]
        except psutil.NoSuchProcess:
            return 0, "process already gone"
    elif name:
        targets = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == name.lower()]
    for p in targets:
        try:
            if p.pid == os.getpid() or p.name().lower() in PROTECTED:
                return killed, f"{p.name()} is protected"
            p.kill()
            killed += 1
        except psutil.AccessDenied:
            return killed, f"access denied for {p.name()} (run server as admin to kill it)"
        except psutil.NoSuchProcess:
            pass
    return killed, None


def focus_window(hwnd):
    hwnd = wt.HWND(int(hwnd))
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    # Alt tap lets SetForegroundWindow work from a background process
    _send([_key(VK["alt"]), _key(VK["alt"], True)])
    user32.SetForegroundWindow(hwnd)


def close_window(hwnd):
    user32.PostMessageW(wt.HWND(int(hwnd)), 0x0010, 0, 0)  # WM_CLOSE


def active_window():
    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        return None
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(wt.HWND(hwnd), ctypes.byref(pid))
    buf = ctypes.create_unicode_buffer(300)
    user32.GetWindowTextW(wt.HWND(hwnd), buf, 300)
    try:
        return {"name": psutil.Process(pid.value).name().lower(), "title": buf.value}
    except Exception:
        return None


_WIN_CACHE = [0.0, []]


def running_apps():
    if time.time() - _WIN_CACHE[0] > 2:
        _WIN_CACHE[:] = [time.time(), {w["name"].lower() for w in list_windows()}]
    return [a["name"] for a in CFG["apps"]
            if (e := wx.app_exe_of(a)) and os.path.basename(e).lower() in _WIN_CACHE[1]]


def find_app(name):
    return next((a for a in CFG["apps"] if a["name"] == name), None)


# ---------------------------------------------------------------- custom keys (macros)
def clean_custom(c):
    steps = []
    for st in (c.get("steps") or [])[:20]:
        t, v = st.get("t"), str(st.get("v", ""))[:2000]
        if t == "wait":
            try:
                v = str(max(0.1, min(10.0, float(v))))
            except ValueError:
                raise ValueError("wait needs a number of seconds")
        elif t == "keys":
            v = "+".join(x.strip().lower() for x in v.split("+"))
            for x in v.split("+"):
                if x not in VK and not (len(x) == 1 and x.isascii() and x.isalnum()):
                    raise ValueError(f"unknown key: {x or '(empty)'}")
        elif t == "volume":
            try:
                v = str(max(0, min(100, round(float(v)))))
            except (ValueError, OverflowError):
                raise ValueError("volume needs a number from 0 to 100")
        elif t == "media":
            if v not in ("play", "next", "prev"):
                raise ValueError("unknown music step")
        elif t == "sound":
            if v not in ("mute", "unmute", "mic off", "mic on"):
                raise ValueError("unknown sound step")
        elif t in features.STEP_KINDS:
            v = features.clean_step(t, v)
        elif t not in ("text", "url", "app"):
            raise ValueError("unknown step")
        if not v:
            raise ValueError("a step is empty")
        steps.append({"t": t, "v": v})
    name = str(c.get("name", "")).strip()[:40]
    if not name or not steps:
        raise ValueError("a name and at least one step are needed")
    return {"id": str(c.get("id") or "c:" + secrets.token_hex(4))[:20], "name": name,
            "icon": str(c.get("icon") or "")[:8], "steps": steps}


def open_url(url):
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    if not url.lower().startswith(("http://", "https://")):
        raise ValueError("only web addresses can be opened")
    os.startfile(url)


def launch(app, new=False):
    exe = wx.app_exe_of(app)
    if exe and not new:
        base = os.path.basename(exe).lower()
        w = next((w for w in list_windows() if w["name"].lower() == base), None)
        if w:
            focus_window(w["hwnd"])
            return "Showing " + app["name"]
    run_shell(app["cmd"])
    return "Opening " + app["name"]


def set_sound(v):
    ev = mic_ev() if v.startswith("mic") else speaker_ev()
    if ev is None:
        raise ValueError("no microphone found")
    ev.SetMute(1 if v in ("mute", "mic off") else 0, None)


def run_custom(c):
    for st in c["steps"]:
        t, v = st["t"], st["v"]
        if t == "wait":
            time.sleep(float(v))
        elif t == "keys":
            press_combo(v)
        elif t == "text":
            type_text(v)
        elif t == "url":
            open_url(v)
        elif t == "volume":
            on_com(_do, "volume", {"value": v})
        elif t == "media":
            media_cmd(v)
        elif t == "sound":
            on_com(set_sound, v)
        elif t == "app":
            app = find_app(v)
            if not app:
                raise ValueError(f"app not found: {v}")
            launch(app)
        elif t in features.STEP_KINDS:
            features.run_step(t, v)
        time.sleep(0.06)


# ---------------------------------------------------------------- system
def run_shell(cmd):
    subprocess.Popen(os.path.expandvars(cmd), shell=True, cwd=str(Path.home()),
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)


def stats():
    vm = psutil.virtual_memory()
    out = {"cpu": psutil.cpu_percent(interval=None), "ram": vm.percent,
           "ram_used_gb": round(vm.used / 1073741824, 1), "ram_total_gb": round(vm.total / 1073741824, 1),
           "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1)}
    b = psutil.sensors_battery()
    if b:
        out["battery"] = round(b.percent)
        out["plugged"] = b.power_plugged
    return out


def set_clipboard(text):
    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $input"],
                   input=text, text=True, encoding="utf-8", creationflags=0x08000000)


def get_clipboard():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, encoding="utf-8", creationflags=0x08000000)
    return (r.stdout or "").rstrip("\r\n")


_SYS_CACHE = [0.0, False]


def system_running():
    """True when the ERP backend (php artisan) runs. Names first, the slow command line only for php.exe;
    the answer is kept 3 s, as every phone asks every 1.5 s."""
    if time.time() - _SYS_CACHE[0] < 3:
        return _SYS_CACHE[1]
    found = False
    for p in psutil.process_iter(["name"]):
        try:
            if (p.info["name"] or "").lower() == "php.exe" and "artisan" in " ".join(p.cmdline()):
                found = True
                break
        except Exception:
            pass
    _SYS_CACHE[:] = [time.time(), found]
    return found


# ---------------------------------------------------------------- the Android app
PAIR = {"lock": threading.Lock(), "until": 0.0}


def pair(body):
    """The app asks for the key. Someone at the PC checks the code and clicks Yes."""
    nonce = str(body.get("nonce", ""))[:64]
    code = features.pair_code(nonce) if nonce else str(body.get("code", ""))
    phone = "".join(c for c in str(body.get("phone", "A phone")) if c.isprintable())[:40] or "A phone"
    if not (code.isdigit() and len(code) == 4):
        return {"ok": False, "error": "bad request"}
    if time.time() < PAIR["until"] or not PAIR["lock"].acquire(blocking=False):
        return {"ok": False, "error": "Wait a moment, then try again."}
    try:
        print(f"  {phone} asks to connect. Code {code}: click Yes on the PC if your phone shows it.\n", flush=True)
        text = (f"{phone} wants to control this PC with Phone Deck.\n\nCode on the phone:   {code}\n\n"
                "Click Yes only if this is your phone and it shows the same code.")
        # Yes/No, No by default, on top of everything, closes by itself after a minute
        r = ctypes.windll.user32.MessageBoxTimeoutW(None, text, "Phone Deck", 0x4 | 0x20 | 0x100 | 0x1000 | 0x10000 | 0x40000, 0, 60000)
        if r == 6:
            return {"ok": True, "key": features.new_device(phone, body.get("_ip", "")), "id": CFG["id"],
                    "name": socket.gethostname(), "fp": features.FP, "tls": CFG["port"] + 1}
        PAIR["until"] = time.time() + 10
        return {"ok": False, "error": "No one clicked Yes on the PC." if r == 32000 else "The PC said no."}
    finally:
        PAIR["lock"].release()


# ---------------------------------------------------------------- sound devices (COM thread)
def audio_devices():
    from pycaw.pycaw import AudioUtilities
    cur = {k: (d.GetId() if d is not None else None) for k, d in (("out", default_dev(0)), ("in", default_dev(1)))}
    out = {"out": [], "in": []}
    enum = AudioUtilities.GetDeviceEnumerator()
    for kind, flow in (("out", 0), ("in", 1)):
        col = enum.EnumAudioEndpoints(flow, 1)  # 1 = connected devices only (all of them is slow)
        for i in range(col.GetCount()):
            dev = col.Item(i)
            did = dev.GetId()
            out[kind].append({"id": did, "name": dev_name(dev), "on": did == cur[kind]})
    return out


def set_audio_device(dev_id):
    from pycaw.pycaw import AudioUtilities
    known = [d["id"] for lst in audio_devices().values() for d in lst]
    if dev_id not in known:
        return False
    AudioUtilities.SetDefaultDevice(dev_id)
    return True


# ---------------------------------------------------------------- files from the phone
UPLOADS = Path.home() / "Downloads" / "Phone Deck"
MAX_UPLOAD = 2 * 1024 ** 3


def safe_name(name):
    name = os.path.basename(str(name).replace("\\", "/"))
    name = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in name).strip(" .")[-150:].strip(" .")
    stem = name.split(".")[0].strip().upper()
    if not name:
        name = "file"
    elif stem in {"CON", "PRN", "AUX", "NUL"} or (len(stem) == 4 and stem[:3] in ("COM", "LPT")):
        name = "_" + name
    return name


def save_upload(name, size, rfile):
    import shutil
    UPLOADS.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(UPLOADS).free < size + 500 * 1024 ** 2:
        raise ValueError("not enough space on the PC")
    part = UPLOADS / f"{secrets.token_hex(6)}.part"
    try:
        with open(part, "wb") as f:
            left = size
            while left:
                chunk = rfile.read(min(262144, left))
                if not chunk:
                    raise ConnectionError("upload cut off")
                f.write(chunk)
                left -= len(chunk)
        base = Path(safe_name(name))
        n = 1
        while True:
            dest = UPLOADS / (base.name if n == 1 else f"{base.stem} ({n}){base.suffix}")
            try:
                os.rename(part, dest)  # on Windows this never overwrites
                return dest.name
            except FileExistsError:
                n += 1
    finally:
        if part.exists():
            part.unlink()


# ---------------------------------------------------------------- files to the phone
OUTBOX = UPLOADS / "To phone"
TICKETS = {}  # one-time download links: {token: (expires, name, bytes or Path)}
T_LOCK = threading.Lock()


def outbox():
    OUTBOX.mkdir(parents=True, exist_ok=True)
    files = [f for f in OUTBOX.iterdir() if f.is_file() and not f.is_symlink() and not f.name.startswith(("~$", "desktop.ini"))]
    files.sort(key=lambda f: -f.stat().st_mtime)
    return [{"name": f.name, "size": f.stat().st_size} for f in files[:200]]


def ticket(name, data):
    with T_LOCK:
        for k in [k for k, v in TICKETS.items() if v[0] < time.time()]:
            del TICKETS[k]
        if len(TICKETS) >= 20:
            raise ValueError("too many downloads at once")
        tok = secrets.token_urlsafe(18)
        TICKETS[tok] = (time.time() + 60, name, data)
    return "/dl/" + tok


# ---------------------------------------------------------------- PC monitor
class Monitor:
    """One sample a second, only while a phone is looking."""
    KEEP = 60

    def __init__(self):
        self.lock, self.hist, self.cores, self.asked, self.running = threading.Lock(), [], [], 0.0, False

    def get(self):
        with self.lock:
            self.asked = time.time()
            if not self.running:
                self.running = True
                self.hist = []
                threading.Thread(target=self._run, daemon=True).start()
            hist, cores = list(self.hist), list(self.cores)
        vm = psutil.virtual_memory()
        disks = []
        for p in psutil.disk_partitions():
            if "cdrom" in p.opts or not p.fstype:
                continue
            try:
                d = psutil.disk_usage(p.mountpoint)
                disks.append({"name": p.mountpoint.rstrip("\\"), "free": round(d.free / 1073741824), "total": round(d.total / 1073741824)})
            except OSError:
                pass
        return {"hist": hist, "cores": cores, "ram_used": round(vm.used / 1073741824, 1),
                "ram_total": round(vm.total / 1073741824, 1), "disks": disks,
                "uptime_h": round((time.time() - psutil.boot_time()) / 3600, 1)}

    def _run(self):
        psutil.cpu_percent(percpu=True)
        net, t = psutil.net_io_counters(), time.time()
        while True:
            time.sleep(1)
            cores = psutil.cpu_percent(percpu=True)
            n, now = psutil.net_io_counters(), time.time()
            dt = max(0.1, now - t)
            row = [round(sum(cores) / max(1, len(cores)), 1), psutil.virtual_memory().percent,
                   max(0, round((n.bytes_recv - net.bytes_recv) / dt)), max(0, round((n.bytes_sent - net.bytes_sent) / dt))]
            net, t = n, now
            with self.lock:
                self.hist = (self.hist + [row])[-self.KEEP:]
                self.cores = cores
                if now - self.asked > 10:
                    self.running = False
                    return


MONITOR = Monitor()


# ---------------------------------------------------------------- timer
TIMER = {"end": 0.0, "done": 0, "job": None}


def timer_set(minutes):
    if TIMER["job"]:
        TIMER["job"].cancel()
    TIMER.update(end=0.0, job=None)
    if minutes <= 0:
        return
    secs = min(minutes, 600) * 60

    def ring():
        import winsound
        TIMER.update(end=0.0, job=None, done=TIMER["done"] + 1)
        for _ in range(3):
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)
    job = threading.Timer(secs, ring)
    job.daemon = True
    TIMER.update(end=time.time() + secs, job=job)
    job.start()


# ---------------------------------------------------------------- actions
COM_ACTIONS = {"volume", "volstep", "mute", "mic", "app_volume", "app_mute", "brightness", "audio_device"}


def do_action_plain(a, body):
    return _do(a, body)


def do_action(a, body):
    return on_com(_do, a, body)


def _do(a, body):
    if a == "media":
        return {"ok": media_cmd(body.get("cmd"), body.get("value"))}
    if a == "volume":
        speaker_ev().SetMasterVolumeLevelScalar(max(0, min(100, float(body["value"]))) / 100, None)
        return {"ok": True}
    if a == "volstep":
        ev = speaker_ev()
        v = ev.GetMasterVolumeLevelScalar() + float(body["value"]) / 100
        ev.SetMasterVolumeLevelScalar(max(0.0, min(1.0, v)), None)
        return {"ok": True}
    if a == "mute":
        ev = speaker_ev()
        ev.SetMute(0 if ev.GetMute() else 1, None)
        return {"ok": True}
    if a == "mic":
        m = mic_ev()
        if m is None:
            return {"ok": False, "error": "no microphone found"}
        want = body.get("mute")
        new = (not m.GetMute()) if want is None else bool(want)
        m.SetMute(1 if new else 0, None)
        return {"ok": True, "mic_muted": new}
    if a in ("app_volume", "app_mute"):
        hit = False
        for name, vol, _ in _app_sessions():
            if name.lower() == str(body.get("name", "")).lower():
                hit = True
                if a == "app_volume":
                    vol.SetMasterVolume(max(0.0, min(1.0, float(body["value"]) / 100)), None)
                else:
                    vol.SetMute(1 if body.get("mute") else 0, None)
        return {"ok": hit, "error": None if hit else "that program has no sound right now"}
    if a == "deck_set":
        deck = body.get("deck")
        if not isinstance(deck, list) or len(deck) > 250 or not all(isinstance(x, str) and len(x) <= 120 for x in deck):
            return {"ok": False, "error": "bad layout"}
        with CFG_LOCK:
            CFG["deck"] = deck
            if isinstance(body.get("colors"), dict):
                CFG["colors"] = {str(k)[:120]: int(v) for k, v in list(body["colors"].items())[:200] if 0 < int(v) <= 7}
            save_config(CFG)
        return {"ok": True}
    if a == "button":  # hold / release, used for dragging
        flags = {("left", True): M_LDOWN, ("left", False): M_LUP, ("right", True): M_RDOWN, ("right", False): M_RUP}
        mouse(flags=flags[(body.get("button", "left"), bool(body.get("down")))])
        return {"ok": True}
    if a == "launch":
        app = find_app(body.get("name"))
        if not app:
            return {"ok": False, "error": "no such app"}
        return {"ok": True, "msg": launch(app, bool(body.get("new")))}
    if a == "brightness":
        ok = wx.brightness_set(body["value"])
        return {"ok": ok, "error": None if ok else "this screen does not support it"}
    if a == "custom_save":
        c = clean_custom(body)
        with CFG_LOCK:
            lst = list(CFG.get("custom", []))
            i = next((i for i, x in enumerate(lst) if x["id"] == c["id"]), None)
            if i is not None:
                lst[i] = c
            elif len(lst) >= 60:
                return {"ok": False, "error": "60 custom keys is the limit"}
            else:
                lst.append(c)
            CFG["custom"] = lst
            save_config(CFG)
        return {"ok": True, "id": c["id"]}
    if a == "custom_remove":
        with CFG_LOCK:
            CFG["custom"] = [x for x in CFG.get("custom", []) if x["id"] != body.get("id")]
            save_config(CFG)
        return {"ok": True}
    if a == "custom_run":
        c = next((x for x in CFG.get("custom", []) if x["id"] == body.get("id")), None)
        if not c:
            return {"ok": False, "error": "no such key"}
        run_custom(c)
        return {"ok": True}
    if a == "app_add_installed":
        name = body.get("name")
        lnk = wx.start_menu().get(name)  # only real Start menu entries
        if not lnk:
            return {"ok": False, "error": "program not found"}
        if find_app(name):
            return {"ok": False, "error": "already in your apps"}
        exe, icon = on_com(wx.read_lnk, lnk)
        with CFG_LOCK:
            CFG["apps"].append({"name": name, "icon": "", "cmd": f'start "" "{lnk}"', "exe": exe, "iconfile": icon})
            save_config(CFG)
        return {"ok": True}
    if a == "app_add":
        name, cmd = (body.get("name") or "").strip(), (body.get("cmd") or "").strip()
        if not name or not cmd:
            return {"ok": False, "error": "name and command are required"}
        if not cmd.lower().startswith("start ") and not cmd.lower().startswith("cmd "):
            cmd = f'start "" "{cmd}"' if not cmd.startswith('"') else f'start "" {cmd}'
        if find_app(name):
            return {"ok": False, "error": "that name is already used"}
        with CFG_LOCK:
            CFG["apps"].append({"name": name, "icon": body.get("icon") or "🚀", "cmd": cmd})
            save_config(CFG)
        return {"ok": True}
    if a == "app_remove":
        with CFG_LOCK:
            i = int(body["index"])
            if 0 <= i < len(CFG["apps"]):
                CFG["apps"].pop(i)
                save_config(CFG)
        return {"ok": True}
    if a == "start_system":
        if not SYSTEM_BAT.exists():
            return {"ok": False, "error": f"not found: {SYSTEM_BAT}"}
        subprocess.Popen(["cmd", "/c", str(SYSTEM_BAT)], cwd=str(SYSTEM_BAT.parent),
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
        return {"ok": True}
    if a == "end_task":
        n, err = end_task(body.get("pid"), body.get("name"))
        return {"ok": n > 0 and not err, "killed": n, "error": err}
    if a == "focus":
        focus_window(body["hwnd"]); return {"ok": True}
    if a == "close":
        close_window(body["hwnd"]); return {"ok": True}
    if a == "keys":
        press_combo(body["combo"]); return {"ok": True}
    if a == "livetype":
        back = max(0, min(300, int(body.get("back", 0))))
        if back:
            _send([k for _ in range(back) for k in (_key(VK["back"]), _key(VK["back"], True))])
        type_text(str(body.get("text", ""))[:2000])
        return {"ok": True}
    if a == "touch":  # fingers on the screen view, as real touches
        wintouch.touch(body.get("c") or [])
        return {"ok": True}
    if a == "audio_device":
        ok = set_audio_device(body.get("id"))
        return {"ok": ok, "error": None if ok else "that device is not connected"}
    if a == "timer":
        timer_set(float(body.get("minutes", 0)))
        return {"ok": True}
    if a == "player":
        ids = [p["id"] for p in on_rt(_run_async, _players())]
        if body.get("id") not in ids:
            return {"ok": False, "error": "that player was closed"}
        PLAYER["id"] = body["id"]
        return {"ok": True}
    if a == "get_file":
        name = body.get("name")
        if name not in [f["name"] for f in outbox()]:  # only files really in the folder
            return {"ok": False, "error": "that file is gone"}
        return {"ok": True, "url": ticket(name, OUTBOX / name)}
    if a == "get_screenshot":
        return {"ok": True, "url": ticket(time.strftime("PC screen %Y-%m-%d %H.%M.%S.png"), wintouch.screenshot_png())}
    if a == "zoom":  # ctrl + wheel
        try:
            _send([_key(VK["ctrl"])])
            mouse(flags=M_WHEEL, data=max(-1200, min(1200, int(body.get("dy", 0)))))
        finally:
            _send([_key(VK["ctrl"], True)])
        return {"ok": True}
    if a == "open_uploads":
        folder = OUTBOX if body.get("out") else UPLOADS
        folder.mkdir(parents=True, exist_ok=True)
        os.startfile(folder)
        return {"ok": True}
    if a == "type":
        type_text(body.get("text", "")); return {"ok": True}
    if a == "mouse":
        mouse(body.get("dx", 0), body.get("dy", 0)); return {"ok": True}
    if a == "click":
        b = body.get("button", "left")
        down, up = (M_RDOWN, M_RUP) if b == "right" else (M_LDOWN, M_LUP)
        mouse(flags=down); mouse(flags=up)
        if body.get("double"):
            mouse(flags=down); mouse(flags=up)
        return {"ok": True}
    if a == "scroll":
        mouse(flags=M_WHEEL, data=int(body.get("dy", 0))); return {"ok": True}
    if a == "clip_set":
        set_clipboard(body.get("text", "")); return {"ok": True}
    if a == "clip_get":
        return {"ok": True, "text": get_clipboard()}
    if a == "open_url":
        if not body.get("url", "").strip():
            return {"ok": False, "error": "empty address"}
        open_url(body["url"])
        return {"ok": True}
    if a == "power":
        cmd = body.get("cmd")
        cmds = {
            "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
            "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
            "shutdown": ["shutdown", "/s", "/t", "5"],
            "restart": ["shutdown", "/r", "/t", "5"],
            "cancel": ["shutdown", "/a"],
        }
        if cmd == "screen_off":
            user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)  # SC_MONITORPOWER off
            return {"ok": True}
        if cmd not in cmds:
            return {"ok": False, "error": "unknown power command"}
        subprocess.Popen(cmds[cmd]); return {"ok": True}
    r = features.do(a, body, body.pop("_dev", None) if isinstance(body, dict) else None)
    if r is not None:
        return r
    return {"ok": False, "error": f"unknown action {a}"}


# ---------------------------------------------------------------- http
MIME = {".html": "text/html; charset=utf-8", ".js": "application/javascript", ".css": "text/css",
        ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml",
        ".webmanifest": "application/manifest+json"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True  # small replies go out at once
    timeout = 75  # drop phones that went silent

    def handle(self):
        try:
            super().handle()
        except (ConnectionError, TimeoutError):
            pass

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, data, ctype="application/json", extra=None):
        body = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        extra = dict(extra or {})
        self.send_header("Cache-Control", extra.pop("Cache-Control", "no-store"))
        for k, v in extra.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _authed(self):
        q = parse_qs(urlparse(self.path).query)
        k = self.headers.get("X-Key") or (q.get("k") or [None])[0]
        self.dev = features.who(k, self.client_address[0]) if k else None
        return self.dev is not None

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/ws/video", "/ws/input") and self.headers.get("Sec-WebSocket-Key"):
            # the key comes in the first message
            if path == "/ws/video":
                return live.video(self, features.key_ok)
            return live.control(self, features.key_ok, lambda a, b: (do_action if a in COM_ACTIONS else do_action_plain)(a, b))
        if path in ("/ws/sound", "/ws/mic", "/ws/cam") and self.headers.get("Sec-WebSocket-Key"):
            return getattr(phonemedia, path[4:])(self, features.key_ok)
        if path == "/api/hello":  # lets the app find this PC; no key, nothing secret
            return self._send(200, {"app": "phone-deck", "id": CFG["id"], "name": socket.gethostname(),
                                    "tls": CFG["port"] + 1, "fp": features.FP, "v": features.VERSION,
                                    "apk": features.apk_latest()[0], "wake": features.macs()})
        if path.startswith("/api/"):
            if not self._authed():
                return self._send(401, {"error": "bad key"})
            if path == "/api/status":
                audio, media = on_com(audio_state), media_info()
                return self._send(200, {"audio": audio, "media": media, "stats": stats(),
                                        "system_running": system_running(), "web": web_version(),
                                        "timer": max(0, round(TIMER["end"] - time.time())) if TIMER["end"] else None,
                                        "timer_done": TIMER["done"],
                                        "active": active_window(), "running": running_apps(), "host": socket.gethostname(),
                                        "lv": features.LIVE, "alert": features._ALERT_N[0]})
            if path == "/api/extras":
                return self._send(200, features.extras())
            if path == "/api/clips":
                return self._send(200, {"clips": features.clips()})
            if path == "/api/alerts":
                after = int((parse_qs(urlparse(self.path).query).get("after") or ["0"])[0] or 0)
                lst, n = features.alerts_after(after)
                return self._send(200, {"alerts": lst, "n": n})
            if path == "/api/apk":
                v, f = features.apk_latest()
                if not f:
                    return self._send(404, {"error": "no app on the PC"})
                return self._send(200, {"ok": True, "v": v, "url": ticket(f.name, f)})
            if path == "/api/apps":
                return self._send(200, {"apps": CFG["apps"], "deck": CFG.get("deck"), "custom": CFG.get("custom", []),
                                        "colors": CFG.get("colors", {}), "keys": sorted(VK)})
            if path == "/api/mixer":
                return self._send(200, {"apps": on_com(mixer_state), "brightness": on_com(wx.brightness_get),
                                        "devices": on_com(audio_devices)})
            if path == "/api/installed":
                return self._send(200, {"names": list(wx.start_menu())})
            if path == "/api/icon":
                app = find_app((parse_qs(urlparse(self.path).query).get("name") or [""])[0])
                ic = app and wx.app_icon_png(app)
                # icons hardly ever change: the phone keeps them a day instead of fetching them all on each start
                return (self._send(200, ic, "image/png", {"Cache-Control": "private, max-age=86400"}) if ic
                        else self._send(404, {"error": "no icon"}, extra={"Cache-Control": "private, max-age=3600"}))
            if path == "/api/screen":
                q = parse_qs(urlparse(self.path).query)
                try:
                    x, y, z, w, jq = (float(q.get(k, [d])[0]) for k, d in (("x", 0), ("y", 0), ("z", 1), ("w", 1280), ("q", 62)))
                    img, seq = wintouch.frame((q.get("s") or ["-"])[0][:20], x, y, z, min(w, 1920), int(jq), "f" in q)
                except Exception:
                    return self._send(503, {"error": "The screen cannot be shown now (locked or an admin prompt)"})
                if img is None:
                    return self._send(204, b"", "image/jpeg")
                return self._send(200, img, "image/jpeg", {"X-Seq": str(seq)})
            if path == "/api/monitor":
                return self._send(200, MONITOR.get())
            if path == "/api/players":
                try:
                    return self._send(200, {"players": on_rt(_run_async, _players())})
                except Exception:
                    return self._send(200, {"players": []})
            if path == "/api/live":
                return self._send(200, {**live.STATS, "age": round(time.time() - live.STATS.get("at", 0))})
            if path == "/api/outbox":
                return self._send(200, {"files": outbox()})
            if path == "/api/art":
                art = media_art()
                if not art:
                    return self._send(404, {"error": "no art"})
                return self._send(200, art[0], art[1])
            if path == "/api/tasks":
                return self._send(200, {"windows": list_windows(), "top": top_processes()})
            return self._send(404, {"error": "not found"})
        if path.startswith("/dl/"):
            return self._download(path[4:])
        # static files (no key needed for the page itself; the API is protected)
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        f = (WEB / rel).resolve()
        if WEB not in f.parents or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        self._send(200, f.read_bytes(), MIME.get(f.suffix, "application/octet-stream"))

    def _download(self, tok):
        from urllib.parse import quote
        with T_LOCK:
            t = TICKETS.pop(tok, None)
        if not t or t[0] < time.time():
            return self._send(404, b"This link was already used or is too old.", "text/plain")
        _, name, data = t
        f = None
        try:
            if isinstance(data, Path):
                f = open(data, "rb")
                size = os.fstat(f.fileno()).st_size
            else:
                import io
                f, size = io.BytesIO(data), len(data)
            self.send_response(200)
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Content-Length", str(size))
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(name, safe=""))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            while size > 0:
                chunk = f.read(min(262144, size))
                if not chunk:
                    self.close_connection = True
                    break
                self.wfile.write(chunk)
                size -= len(chunk)
        except FileNotFoundError:
            self._send(404, b"That file is gone.", "text/plain")
        finally:
            if f:
                f.close()

    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/pair":
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 < n < 2000:
                self.close_connection = True
                return self._send(413, {"ok": False, "error": "bad request"})
            try:
                body = json.loads(self.rfile.read(n))
            except Exception:
                body = {}
            body = body if isinstance(body, dict) else {}
            body["_ip"] = self.client_address[0]
            return self._send(200, pair(body))
        if not self._authed():
            self.close_connection = True  # the body was not read
            return self._send(401, {"error": "bad key"})
        n = int(self.headers.get("Content-Length") or 0)
        if n < 0 or n > (MAX_UPLOAD if path == "/api/upload" else 1_000_000):
            self.close_connection = True
            return self._send(413, {"ok": False, "error": "too big"})
        if path == "/api/upload":
            try:
                name = (parse_qs(urlparse(self.path).query).get("name") or ["file"])[0]
                return self._send(200, {"ok": True, "name": save_upload(name, n, self.rfile)})
            except (ConnectionError, TimeoutError):
                raise
            except Exception as e:
                self.close_connection = True
                return self._send(200, {"ok": False, "error": str(e)})
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            body = {}
        if path == "/api/report":  # the phone app's screen report, for fixing its layout
            txt = str(body.get("text", ""))[:4000]
            (HERE / "phone-report.txt").write_text(txt, encoding="utf-8")
            return self._send(200, {"ok": True})
        if path.startswith("/api/do/"):
            try:
                name = path[len("/api/do/"):]
                if isinstance(body, dict):
                    body["_dev"] = self.dev
                fn = do_action if name in COM_ACTIONS else do_action_plain
                return self._send(200, fn(name, body))
            except Exception as e:
                return self._send(200, {"ok": False, "error": str(e)})
        self._send(404, {"error": "not found"})


def lan_ips():
    """[(address, adapter)] the phone can use: Wi-Fi, hotspot or cable. The one with internet comes first."""
    first = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        first = s.getsockname()[0]
        s.close()
    except OSError:
        pass
    up, ips = psutil.net_if_stats(), []
    for name, addrs in psutil.net_if_addrs().items():
        if name.startswith("vEthernet") or name not in up or not up[name].isup:
            continue
        for a in addrs:
            if a.family == socket.AF_INET and (a.address == first or a.address.startswith(("192.168.", "10."))
                                               or re.match(r"172\.(1[6-9]|2\d|3[01])\.", a.address)):
                ips.append((a.address, name))
    return sorted(ips, key=lambda x: x[0] != first)


def show_addresses(ips):
    """Prints the address and a QR code for every way in."""
    port, key = CFG["port"], CFG["key"]
    if not ips:
        print("  No network yet - connect to Wi-Fi, the phone's hotspot, or the cable.\n", flush=True)
    for ip, name in ips:
        url = f"http://{ip}:{port}/?k={key}"
        print(f"  {name}:  {url}", flush=True)
        try:
            import qrcode
            qr = qrcode.QRCode(border=1)
            qr.add_data(url)
            qr.print_ascii(invert=True)
        except Exception:
            pass
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-NetConnectionProfile | Where-Object { "
                              "$_.NetworkCategory -eq 'Public' -and $_.InterfaceAlias -notlike 'vEthernet*' } | "
                              "ForEach-Object { $_.Name }"], capture_output=True, text=True, timeout=20,
                             creationflags=0x08000000).stdout.split("\n")
        for n in filter(None, (x.strip() for x in out)):
            print(f"  ! Windows set \"{n}\" to Public, so the phone cannot load the deck on it.\n"
                  "    If you trust it: Settings > Network & internet > its properties > Private network.\n", flush=True)
    except Exception:
        pass


def follow_network(ips):
    """New Wi-Fi, hotspot or cable: show the new QR code by itself."""
    while True:
        time.sleep(5)
        try:
            new = lan_ips()
            if sorted(new) != sorted(ips):
                time.sleep(3)
                ips = lan_ips()
                print("\n  The network changed. Scan the new code:\n")
                show_addresses(ips)
        except Exception:
            pass


def web_version():
    return max(int(f.stat().st_mtime) for f in WEB.iterdir() if f.is_file())


RESTART = 75


def watch(parent):
    """Child process: restart when the code changes, stop when the window is gone."""
    def stamp():
        return {f.name: f.stat().st_mtime for f in HERE.glob("*.py")}
    start = stamp()
    while True:
        time.sleep(2)
        if not psutil.pid_exists(parent):
            os._exit(0)
        try:
            new = stamp()
            if new != start:
                time.sleep(2)  # let the copy finish
                if stamp() == new:
                    for f in HERE.glob("*.py"):
                        compile(f.read_text(encoding="utf-8"), f.name, "exec")
                    print("  Updated - restarting\n", flush=True)
                    os._exit(RESTART)
        except (OSError, SyntaxError, ValueError):
            pass


CHILD = {"p": None, "stop": False}


def stop_child(restart=False):
    CHILD["stop"] = not restart
    p = CHILD["p"]
    if p and p.poll() is None:
        p.terminate()


def supervise(log=None):
    """Keeps the server alive: restarts it after an update or a crash."""
    fails = 0
    exe = sys.executable
    if log and exe.lower().endswith("pythonw.exe"):
        exe = exe[:-5] + ".exe"  # python.exe, without a window
    while not CHILD["stop"]:
        t = time.time()
        try:
            kw = {"stdout": log, "stderr": log, "creationflags": 0x08000000} if log else {}
            CHILD["p"] = subprocess.Popen([exe, str(HERE / "server.py"), "--child", str(os.getpid())], **kw)
            code = CHILD["p"].wait()
        except KeyboardInterrupt:
            return
        if CHILD["stop"]:
            return
        if code == RESTART or CHILD.pop("restart", False):  # an update, or Restart in the tray menu
            fails = 0
            continue
        # never give up: an unexpected stop (even code 0) restarts it; many quick stops in a row wait longer
        fails = 1 if time.time() - t > 60 else fails + 1
        wait = 2 if fails < 5 else 30
        if fails == 5:
            print("  The server keeps stopping. Is another Phone Deck window open? Trying every 30 s.", flush=True)
        print(time.strftime("%Y-%m-%d %H:%M:%S") + f"  The server stopped (code {code}) - starting it again in {wait} s\n", flush=True)
        for _ in range(wait * 10):
            if CHILD["stop"]:
                return
            time.sleep(0.1)


class TLSServer(ThreadingHTTPServer):
    """The same deck on port+1, encrypted. The handshake runs in the request's own thread."""
    def __init__(self, addr, handler, ctx):
        super().__init__(addr, handler)
        self.ctx = ctx

    def get_request(self):
        conn, addr = super().get_request()
        return self.ctx.wrap_socket(conn, server_side=True, do_handshake_on_connect=False), addr


def start_tls(port):
    import ssl
    try:
        cert, key, features.FP = features.tls_files()
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(cert, key)
        srv = TLSServer(("0.0.0.0", port), Handler, ctx)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
    except Exception as e:
        print(f"  Encrypted port {port} is off: {e}", flush=True)


def main():
    port = CFG["port"]
    psutil.cpu_percent(interval=None)
    features.init(sys.modules[__name__])
    start_tls(port + 1)
    srv = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    ips = lan_ips()
    print("\n  PHONE DECK is running\n")
    show_addresses(ips)
    threading.Thread(target=follow_network, args=(ips,), daemon=True).start()
    print("  Scan the QR with your phone camera. Ctrl+C to stop.\n")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    if sys.stdout and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--child" in sys.argv:
        threading.Thread(target=watch, args=(int(sys.argv[sys.argv.index("--child") + 1]),), daemon=True).start()
        main()
    elif "--tray" in sys.argv:
        import tray

        def stop(restart=False):
            CHILD["restart"] = restart
            stop_child(restart)
        tray.run(supervise, stop)
    else:
        supervise()
