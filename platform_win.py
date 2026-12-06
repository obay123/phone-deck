"""Windows side of Phone Deck: input, sound, music, windows, apps, power and the live screen."""
import sys
sys.coinit_flags = 0  # COM in multithreaded mode (MTA) - must be set before comtypes is imported
import asyncio
import ctypes
import ctypes.wintypes as wt
import gc
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psutil

import winextras as wx
import wintouch

wintouch.dpi_aware()

NAME = "Windows"
NO_WINDOW = 0x08000000
# First start: only the ones that are on this PC (one browser, one editor, one terminal)
BROWSERS = [("Chrome", "chrome"), ("Brave", "brave"), ("Firefox", "firefox"), ("Edge", "msedge")]
EDITORS = [("VS Code", "code"), ("Cursor", r"%LOCALAPPDATA%\Programs\cursor\Cursor.exe")]
TERMINALS = [("Warp", r"%LOCALAPPDATA%\Programs\Warp\warp.exe"), ("Terminal", "wt")]
DEFAULT_APPS = [
    {"name": "Explorer", "icon": "📁", "cmd": "start \"\" explorer"},
    {"name": "YouTube Music", "icon": "🎵", "cmd": "start \"\" https://music.youtube.com"},
    {"name": "Task Manager", "icon": "📊", "cmd": "start \"\" taskmgr"},
    {"name": "Settings", "icon": "⚙️", "cmd": "start \"\" ms-settings:"},
    {"name": "Notepad", "icon": "📝", "cmd": "start \"\" notepad"},
    {"name": "Calculator", "icon": "🧮", "cmd": "start \"\" calc"},
]


def first_apps():
    found = []
    for group, icon in ((BROWSERS, "🌐"), (EDITORS, "💻"), (TERMINALS, "⌨️")):
        for name, cmd in group:
            if wx.app_exe(cmd) or (cmd == "wt" and shutil.which("wt")):
                found.append({"name": name, "icon": icon, "cmd": f'start "" "{cmd}"' if "\\" in cmd else f'start "" {cmd}'})
                break
    return found + DEFAULT_APPS


# Processes we never kill from the phone
PROTECTED = {"csrss.exe", "wininit.exe", "winlogon.exe", "lsass.exe", "services.exe",
             "smss.exe", "system", "dwm.exe", "svchost.exe", "fontdrvhost.exe"}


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


def backspace(n):
    _send([k for _ in range(n) for k in (_key(VK["back"]), _key(VK["back"], True))])


def mouse(dx=0, dy=0, flags=M_MOVE, data=0):
    _send([INPUT(type=INPUT_MOUSE, u=_INPUTUNION(mi=MOUSEINPUT(dx=int(dx), dy=int(dy), mouseData=ctypes.c_ulong(int(data) & 0xFFFFFFFF).value, dwFlags=flags)))])


def mouse_move(dx, dy):
    mouse(dx, dy)


def mouse_button(button, down):
    flags = {("left", True): M_LDOWN, ("left", False): M_LUP, ("right", True): M_RDOWN, ("right", False): M_RUP}
    mouse(flags=flags[(button, bool(down))])


def click(button, double=False):
    down, up = (M_RDOWN, M_RUP) if button == "right" else (M_LDOWN, M_LUP)
    mouse(flags=down); mouse(flags=up)
    if double:
        mouse(flags=down); mouse(flags=up)


def scroll(dy):
    """dy in wheel units: 120 is one notch, more than 0 is up."""
    mouse(flags=M_WHEEL, data=int(dy))


def zoom(dy):
    try:
        _send([_key(VK["ctrl"])])
        mouse(flags=M_WHEEL, data=dy)
    finally:
        _send([_key(VK["ctrl"], True)])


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


def set_volume(pct):
    speaker_ev().SetMasterVolumeLevelScalar(max(0, min(100, float(pct))) / 100, None)


def volume_step(delta):
    ev = speaker_ev()
    v = ev.GetMasterVolumeLevelScalar() + float(delta) / 100
    ev.SetMasterVolumeLevelScalar(max(0.0, min(1.0, v)), None)


def toggle_mute():
    ev = speaker_ev()
    ev.SetMute(0 if ev.GetMute() else 1, None)


def mic_mute(want=None):
    """Mutes (True), unmutes (False) or flips (None) the mic. The new state, or None without a mic."""
    m = mic_ev()
    if m is None:
        return None
    new = (not m.GetMute()) if want is None else bool(want)
    m.SetMute(1 if new else 0, None)
    return new


def app_volume(name, pct=None, mute=None):
    hit = False
    for n, vol, _ in _app_sessions():
        if n.lower() == str(name).lower():
            hit = True
            if pct is not None:
                vol.SetMasterVolume(max(0.0, min(1.0, float(pct) / 100)), None)
            if mute is not None:
                vol.SetMute(1 if mute else 0, None)
    return hit


def set_sound(v):
    ev = mic_ev() if v.startswith("mic") else speaker_ev()
    if ev is None:
        raise ValueError("no microphone found")
    ev.SetMute(1 if v in ("mute", "mic off") else 0, None)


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


def players():
    try:
        return on_rt(_run_async, _players())
    except Exception:
        return []


def set_player(pid):
    if pid not in [p["id"] for p in on_rt(_run_async, _players())]:
        return False
    PLAYER["id"] = pid
    return True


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


def running_apps(apps):
    if time.time() - _WIN_CACHE[0] > 2:
        _WIN_CACHE[:] = [time.time(), {w["name"].lower() for w in list_windows()}]
    return [a["name"] for a in apps
            if (e := wx.app_exe_of(a)) and os.path.basename(e).lower() in _WIN_CACHE[1]]


def focus_app(app):
    """Brings the app's window to the front. False when it has none."""
    exe = wx.app_exe_of(app)
    if not exe:
        return False
    base = os.path.basename(exe).lower()
    w = next((w for w in list_windows() if w["name"].lower() == base), None)
    if not w:
        return False
    focus_window(w["hwnd"])
    return True


# ---------------------------------------------------------------- apps
def installed_names():
    return list(wx.start_menu())


def installed_app(name):
    """The app entry for an installed program, or None."""
    lnk = wx.start_menu().get(name)  # only real Start menu entries
    if not lnk:
        return None
    exe, icon = on_com(wx.read_lnk, lnk)
    return {"name": name, "icon": "", "cmd": f'start "" "{lnk}"', "exe": exe, "iconfile": icon}


def app_cmd(cmd):
    """A command typed on the phone, made ready to run."""
    if not cmd.lower().startswith("start ") and not cmd.lower().startswith("cmd "):
        cmd = f'start "" "{cmd}"' if not cmd.startswith('"') else f'start "" {cmd}'
    return cmd


app_icon_png = wx.app_icon_png
brightness_get = wx.brightness_get
brightness_set = wx.brightness_set


# ---------------------------------------------------------------- system
def run_shell(cmd):
    subprocess.Popen(os.path.expandvars(cmd), shell=True, cwd=str(Path.home()),
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)


def open_uri(target):
    os.startfile(target)


def run_script(path):
    subprocess.Popen(["cmd", "/c", str(path)], cwd=str(path.parent), creationflags=subprocess.CREATE_NEW_CONSOLE)


def set_clipboard(text):
    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $input"],
                   input=text, text=True, encoding="utf-8", creationflags=NO_WINDOW)


def get_clipboard():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"],
                       capture_output=True, text=True, encoding="utf-8", creationflags=NO_WINDOW)
    return (r.stdout or "").rstrip("\r\n")


def beep():
    import winsound
    for _ in range(3):
        winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS)


def power(cmd):
    cmds = {
        "lock": ["rundll32.exe", "user32.dll,LockWorkStation"],
        "sleep": ["rundll32.exe", "powrprof.dll,SetSuspendState", "0,1,0"],
        "shutdown": ["shutdown", "/s", "/t", "5"],
        "restart": ["shutdown", "/r", "/t", "5"],
        "cancel": ["shutdown", "/a"],
    }
    if cmd == "screen_off":
        user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)  # SC_MONITORPOWER off
        return
    if cmd not in cmds:
        raise ValueError("unknown power command")
    subprocess.Popen(cmds[cmd])


def rename_new(src, dest):
    os.rename(src, dest)  # on Windows this never overwrites


def network_warnings():
    out = []
    try:
        names = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-NetConnectionProfile | Where-Object { "
                                "$_.NetworkCategory -eq 'Public' -and $_.InterfaceAlias -notlike 'vEthernet*' } | "
                                "ForEach-Object { $_.Name }"], capture_output=True, text=True, timeout=20,
                               creationflags=NO_WINDOW).stdout.split("\n")
        for n in filter(None, (x.strip() for x in names)):
            out.append(f"Windows set \"{n}\" to Public, so the phone cannot load the deck on it.\n"
                       "    If you trust it: Settings > Network & internet > its properties > Private network.")
    except Exception:
        pass
    return out


def tips():
    if not shutil.which("ffmpeg"):
        return ["Tip: for the smooth 60 fps screen, run:  winget install Gyan.FFmpeg  and start the deck again."]
    return []


def skip_iface(name):
    return name.startswith("vEthernet")


# ---------------------------------------------------------------- screen
touch = wintouch.touch
frame = wintouch.frame
screenshot_png = wintouch.screenshot_png

ENCODERS = [
    ["-c:v", "h264_amf", "-usage", "ultralowlatency", "-rc", "cbr", "-profile:v", "constrained_baseline"],
    ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ull", "-rc", "cbr", "-profile:v", "baseline"],
    ["-c:v", "h264_mf", "-hw_encoding", "1", "-scenario", "display_remoting", "-rate_control", "cbr"],
    ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-profile:v", "baseline"],
]


class VideoSource:
    """ffmpeg copies the screen on the graphics card (Desktop Duplication) and packs it as H.264 with the
    hardware encoder, as fragmented MP4."""
    encoders = ENCODERS

    def missing(self):
        return None if shutil.which("ffmpeg") else "no ffmpeg"

    def start(self, enc, height, kbit):
        out = __import__("live").OUTPUT  # which screen (a second monitor can be chosen on the phone)
        size = "" if height >= 1080 else f",scale=-2:{height}:flags=fast_bilinear"
        return subprocess.Popen(
            [shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "quiet", "-nostdin",
             *(["-init_hw_device", f"d3d11va=dd:{out['adapter']}", "-filter_hw_device", "dd"] if out.get("adapter") else []),
             "-filter_complex", f"ddagrab=output_idx={out['idx']}:framerate=60:draw_mouse=0,hwdownload,format=bgra{size},format=nv12",
             "-fps_mode", "passthrough", *enc, "-b:v", f"{kbit}k", "-maxrate", f"{kbit}k", "-bufsize", f"{kbit // 12}k",
             "-g", "120", "-bf", "0", "-f", "mp4", "-movflags", "empty_moov+default_base_moof+frag_every_frame",
             "-flush_packets", "1", "pipe:1"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0, creationflags=NO_WINDOW)

    def close(self):
        pass


class CURSORINFO(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("flags", wt.DWORD), ("cur", wt.HANDLE), ("pt", wt.POINT)]


_u = ctypes.WinDLL("user32")
_u.LoadCursorW.argtypes, _u.LoadCursorW.restype = [wt.HINSTANCE, ctypes.c_void_p], wt.HANDLE
_SHAPES = {}


def pointer():
    """[x, y, shape] in fractions of the screen; shape 0 hidden, 1 arrow, 2 text, 3 hand."""
    if not _SHAPES:
        _SHAPES.update({_u.LoadCursorW(None, 32513): 2, _u.LoadCursorW(None, 32649): 3})
    c = CURSORINFO(size=ctypes.sizeof(CURSORINFO))
    if not _u.GetCursorInfo(ctypes.byref(c)):
        return [0, 0, 0]
    a = __import__("live").OUTPUT["area"] or (0, 0, _u.GetSystemMetrics(0), _u.GetSystemMetrics(1))
    x, y = (c.pt.x - a[0]) / a[2], (c.pt.y - a[1]) / a[3]
    if c.flags != 1 or not (0 <= x < 1 and 0 <= y < 1):
        return [0, 0, 0]
    return [round(x, 5), round(y, 5), _SHAPES.get(c.cur, 1)]
