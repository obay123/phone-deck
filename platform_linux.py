"""Linux (GNOME) side of Phone Deck: input, sound, music, windows, apps, power and the live screen.

Input, the clipboard and the screen go through GNOME itself (gnome.py), so they work on Wayland.
Sound uses PipeWire (wpctl, pw-dump), music the MPRIS players. The window list needs the small
Phone Deck GNOME extension (linux/phonedeck@phonedeck.local); without it the rest still works.
"""
import io
import json
import os
import re
import shutil
import subprocess
import threading
import time
import urllib.request
import zlib
from pathlib import Path

import gi
import psutil
from gi.repository import Gio, GLib

import gnome

NAME = "Linux"
DEVNULL = subprocess.DEVNULL


# ---------------------------------------------------------------- apps on the first start
def _desktop(*ids):
    for i in ids:
        try:
            info = Gio.DesktopAppInfo.new(i)
        except TypeError:
            info = None
        if info:
            return info
    return None


def _entry(info, name=None, icon=""):
    return {"name": name or info.get_name(), "icon": icon, "cmd": f"gio launch '{info.get_filename()}'",
            "desktop": info.get_id(), "exe": _exe_of(info)}


FIRST = [
    ("🌐", None, ["google-chrome.desktop", "brave-browser.desktop", "firefox.desktop", "firefox_firefox.desktop",
                  "org.mozilla.firefox.desktop", "microsoft-edge.desktop", "chromium.desktop", "chromium_chromium.desktop"]),
    ("💻", None, ["code.desktop", "code_code.desktop", "com.visualstudio.code.desktop", "cursor.desktop"]),
    ("⌨️", "Terminal", ["org.gnome.Terminal.desktop", "org.gnome.Ptyxis.desktop", "org.gnome.Console.desktop",
                        "com.mitchellh.ghostty.desktop", "dev.warp.Warp.desktop"]),
    ("📁", "Files", ["org.gnome.Nautilus.desktop", "nautilus.desktop"]),
    ("🎵", "YouTube Music", None),
    ("📊", "System Monitor", ["org.gnome.SystemMonitor.desktop", "gnome-system-monitor.desktop"]),
    ("⚙️", "Settings", ["org.gnome.Settings.desktop", "gnome-control-center.desktop"]),
    ("📝", "Text Editor", ["org.gnome.TextEditor.desktop", "org.gnome.gedit.desktop"]),
    ("🧮", "Calculator", ["org.gnome.Calculator.desktop", "gnome-calculator.desktop"]),
]


def first_apps():
    out = []
    for icon, name, ids in FIRST:
        if ids is None:
            out.append({"name": name, "icon": icon, "cmd": "xdg-open https://music.youtube.com"})
            continue
        info = _desktop(*ids)
        if info:
            out.append(_entry(info, name, icon))
    return out


# Processes we never kill from the phone (killing gnome-shell on Wayland ends the whole session)
PROTECTED = {"systemd", "gnome-shell", "gnome-session-binary", "gnome-session", "xwayland", "pipewire",
             "pipewire-pulse", "wireplumber", "dbus-daemon", "dbus-broker", "gdm", "gdm-wayland-session",
             "gsd-power", "gnome-keyring-daemon", "polkitd", "networkmanager", "init", "kthreadd"}


# ---------------------------------------------------------------- the GNOME session for input
_IN, _IN_LOCK = None, threading.Lock()


def _input():
    """The remote desktop session (made on first use, again after the screen was locked)."""
    global _IN
    with _IN_LOCK:
        if _IN is None or not _IN.alive:
            if _IN is not None:
                _IN.stop()
            _IN = gnome.Cast(cursor=0, remote=True)
        return _IN


def _with_input(fn):
    """Runs fn(session); a session GNOME closed meanwhile is made again once."""
    s = _input()
    try:
        return fn(s)
    except GLib.Error:
        if s.alive:
            s.closed.set()
        return fn(_input())


# ---------------------------------------------------------------- keys (evdev codes)
VK = {
    "ctrl": 29, "alt": 56, "shift": 42, "win": 125, "tab": 15, "enter": 28,
    "esc": 1, "space": 57, "back": 14, "del": 111, "left": 105, "up": 103,
    "right": 106, "down": 108, "home": 102, "end": 107, "pgup": 104, "pgdn": 109,
    "prtsc": 99, "comma": 51, "period": 52, "slash": 53, "minus": 12, "equals": 13, "backquote": 41,
    **{f"f{n}": 58 + n for n in range(1, 11)}, "f11": 87, "f12": 88,
    "play": 164, "next": 163, "prev": 165, "stop": 166,
    "volmute": 113, "voldown": 114, "volup": 115,
}
LETTERS = dict(zip("qwertyuiop", range(16, 26)))
LETTERS.update(zip("asdfghjkl", range(30, 39)))
LETTERS.update(zip("zxcvbnm", range(44, 51)))
LETTERS.update(zip("1234567890", range(2, 12)))
# Windows shortcuts the phone sends, as GNOME does them
ALIASES = {
    "win+shift+s": "prtsc",            # screenshot tool
    "win+tab": "win",                  # Activities overview
    "ctrl+win+left": "ctrl+alt+left",  # workspaces
    "ctrl+win+right": "ctrl+alt+right",
}
BTN = {"left": 272, "right": 273, "middle": 274}


def _codes(combo):
    out = []
    for part in combo.lower().split("+"):
        part = part.strip()
        if part in VK:
            out.append(VK[part])
        elif part in LETTERS:
            out.append(LETTERS[part])
        else:
            raise ValueError(f"unknown key: {part}")
    return out


def press_combo(combo):
    combo = "+".join(x.strip() for x in combo.lower().split("+"))
    if combo == "ctrl+shift+esc":  # Task Manager
        info = _desktop("org.gnome.SystemMonitor.desktop", "gnome-system-monitor.desktop")
        if info:
            return run_shell(f"gio launch '{info.get_filename()}'")
    if combo == "ctrl+v" and _terminal_in_front():  # terminals paste with ctrl+shift+v
        combo = "ctrl+shift+v"
    codes = _codes(ALIASES.get(combo, combo))

    def go(s):
        for c in codes:
            s.keycode(c, True)
        for c in reversed(codes):
            s.keycode(c, False)
    _with_input(go)


# Layouts whose letters are not the Latin ones: there, Latin text is pasted instead of typed
NON_LATIN = {"ara", "ir", "af", "iq", "sy", "pk", "il", "ru", "ua", "by", "bg", "mk", "rs", "kz", "kg", "tj", "mn",
             "gr", "th", "ge", "am", "in", "bd", "np", "lk", "la", "kh", "mm", "et", "mv", "tm", "uz", "kr", "jp", "cn"}


def _latin_layout():
    try:
        s = Gio.Settings.new("org.gnome.desktop.input-sources")
        src = list(s.get_value("mru-sources")) or list(s.get_value("sources"))
        if not src:
            return True
        kind, name = src[0]
        return kind == "xkb" and name.split("+")[0] not in NON_LATIN
    except Exception:
        return True


def _terminal_in_front():
    a = active_window()
    return bool(a and re.search(r"term|kgx|ptyxis|konsole|alacritty|kitty|ghostty|warp|tilix", a["name"]))


def type_text(text):
    if not text:
        return
    if all(c == "\n" or c == "\t" or " " <= c <= "~" for c in text) and _latin_layout():
        def go(s):
            for ch in text:
                if ch in "\n\t":
                    code = VK["enter" if ch == "\n" else "tab"]
                    s.keycode(code, True); s.keycode(code, False)
                else:
                    s.keysym(ord(ch), True); s.keysym(ord(ch), False)
        return _with_input(go)
    # Other letters may not be on the keyboard layout: paste them
    set_clipboard(text)
    time.sleep(0.05)
    press_combo("ctrl+v")


def backspace(n):
    def go(s):
        for _ in range(n):
            s.keycode(VK["back"], True); s.keycode(VK["back"], False)
    _with_input(go)


def mouse_move(dx, dy):
    _with_input(lambda s: s.move(dx, dy))


def mouse_button(button, down):
    _with_input(lambda s: s.button(BTN.get(button, 272), bool(down)))


def click(button, double=False):
    b = BTN.get(button, 272)

    def go(s):
        for _ in range(2 if double else 1):
            s.button(b, True); s.button(b, False)
    _with_input(go)


def scroll(dy):
    """dy in Windows wheel units: 120 is one notch, more than 0 is up. GNOME: 10 is one notch, more than 0 is down."""
    _with_input(lambda s: s.scroll(0, -float(dy) / 12))


_ZOOM = [0.0]


def zoom(dy):
    _ZOOM[0] += dy
    steps = int(_ZOOM[0] / 120)
    if not steps:
        return
    _ZOOM[0] -= steps * 120

    def go(s):
        s.keycode(VK["ctrl"], True)
        try:
            s.scroll_steps(-steps)
        finally:
            s.keycode(VK["ctrl"], False)
    _with_input(go)


# ---------------------------------------------------------------- touch
class Touch:
    """Takes full finger states [(id, x, y)] (fractions of the screen) and plays them as real touches."""
    MAX = 5

    def __init__(self):
        self.lock, self.down, self.last = threading.Lock(), {}, time.time()
        threading.Thread(target=self._watch, daemon=True, name="touch").start()

    def put(self, fingers):
        clean = {}
        for f in fingers[:self.MAX]:
            x, y = float(f[1]), float(f[2])
            if not (x == x and y == y):  # NaN
                raise ValueError("bad position")
            clean[int(f[0]) % 1000] = (max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))
        with self.lock:
            self.last = time.time()
            _with_input(lambda s: self._play(s, clean))

    def _play(self, s, want):
        W, H = s.size
        for fid, (slot, _, _) in list(self.down.items()):
            if fid not in want:
                s.touch_up(slot)
                del self.down[fid]
        for fid, (fx, fy) in want.items():
            x, y = min(W - 1, fx * W), min(H - 1, fy * H)
            if fid in self.down:
                slot = self.down[fid][0]
                s.touch_move(slot, x, y)
            else:
                used = {v[0] for v in self.down.values()}
                slot = next((n for n in range(self.MAX) if n not in used), None)
                if slot is None:
                    continue
                s.touch_down(slot, x, y)
            self.down[fid] = (slot, x, y)

    def _watch(self):
        """A phone that vanished must not hold a finger down."""
        while True:
            time.sleep(0.5)
            with self.lock:
                if self.down and time.time() - self.last > 1.5:
                    try:
                        _with_input(lambda s: self._play(s, {}))
                    except Exception:
                        self.down = {}


_TOUCH, _TLOCK = None, threading.Lock()


def touch(fingers):
    global _TOUCH
    with _TLOCK:
        if _TOUCH is None:
            _TOUCH = Touch()
    _TOUCH.put(fingers)


# ---------------------------------------------------------------- sound (PipeWire)
def _wpctl(*args, timeout=3):
    r = subprocess.run(["wpctl", *args], capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise ValueError((r.stderr or r.stdout).strip() or "wpctl failed")
    return r.stdout


def _get_volume(target):
    """(percent, muted) of a sink, source or stream."""
    out = _wpctl("get-volume", str(target))
    m = re.search(r"Volume:\s*([\d.]+)", out)
    if not m:
        raise ValueError("no sound device found")
    return round(float(m.group(1)) * 100), "[MUTED]" in out


def _dump():
    return json.loads(subprocess.run(["pw-dump"], capture_output=True, text=True, timeout=5).stdout or "[]")


def _nodes(dump, cls):
    for o in dump:
        props = (o.get("info") or {}).get("props") or {}
        if o.get("type") == "PipeWire:Interface:Node" and props.get("media.class") == cls:
            yield o, props


def _defaults(dump):
    out = {}
    for o in dump:
        if o.get("type") == "PipeWire:Interface:Metadata" and (o.get("props") or {}).get("metadata.name") == "default":
            for e in o.get("metadata") or []:
                if e.get("key") in ("default.audio.sink", "default.audio.source"):
                    v = e.get("value")
                    out[e["key"].split(".")[-1]] = v.get("name") if isinstance(v, dict) else v
    return out


_DEV = {"at": 0.0, "name": None}


def _default_name():
    """Name of the default output, looked up at most every 5 s."""
    if time.time() - _DEV["at"] > 5:
        try:
            out = _wpctl("inspect", "@DEFAULT_AUDIO_SINK@")
            m = re.search(r'node\.description = "(.*)"', out) or re.search(r'node\.nick = "(.*)"', out)
            _DEV["name"] = m.group(1) if m else None
        except Exception:
            _DEV["name"] = None
        _DEV["at"] = time.time()
    return _DEV["name"]


def audio_state():
    out = {"volume": None, "muted": None, "mic_muted": None, "device": None}
    try:
        out["volume"], out["muted"] = _get_volume("@DEFAULT_AUDIO_SINK@")
        out["device"] = _default_name()
    except Exception as e:
        out["audio_error"] = str(e)
    try:
        out["mic_muted"] = _get_volume("@DEFAULT_AUDIO_SOURCE@")[1]
    except Exception:
        pass
    return out


def set_volume(pct):
    _wpctl("set-volume", "@DEFAULT_AUDIO_SINK@", f"{max(0, min(100, float(pct))) / 100:.3f}")


def volume_step(delta):
    d = float(delta)
    _wpctl("set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{abs(d) / 100:.3f}{'+' if d >= 0 else '-'}")


def toggle_mute():
    _wpctl("set-mute", "@DEFAULT_AUDIO_SINK@", "toggle")


def mic_mute(want=None):
    try:
        cur = _get_volume("@DEFAULT_AUDIO_SOURCE@")[1]
    except Exception:
        return None
    new = (not cur) if want is None else bool(want)
    _wpctl("set-mute", "@DEFAULT_AUDIO_SOURCE@", "1" if new else "0")
    return new


def set_sound(v):
    if v.startswith("mic"):
        if mic_mute(v == "mic off") is None:
            raise ValueError("no microphone found")
    else:
        _wpctl("set-mute", "@DEFAULT_AUDIO_SINK@", "1" if v == "mute" else "0")


def _streams(dump):
    """[(app name, node id, volume %, muted, playing)] for every program with sound."""
    for o, p in _nodes(dump, "Stream/Output/Audio"):
        name = p.get("application.process.binary") or p.get("application.name") or p.get("node.name") or "?"
        vol, muted = 100, False
        for pr in ((o.get("info") or {}).get("params") or {}).get("Props") or []:
            if "channelVolumes" in pr:
                cv = pr["channelVolumes"] or [1.0]
                vol = round(max(cv) ** (1 / 3) * 100)  # PipeWire keeps it cubed
                muted = bool(pr.get("mute"))
                break
        yield name, o["id"], vol, muted, (o.get("info") or {}).get("state") == "running"


def mixer_state():
    apps = {}
    for name, _, vol, muted, playing in _streams(_dump()):
        d = apps.setdefault(name, {"name": name, "volume": 0, "muted": True, "active": False})
        d["volume"] = max(d["volume"], vol)
        d["muted"] = d["muted"] and muted
        d["active"] = d["active"] or playing
    return sorted(apps.values(), key=lambda d: (not d["active"], d["name"].lower()))


def app_volume(name, pct=None, mute=None):
    hit = False
    for n, nid, *_ in _streams(_dump()):
        if n.lower() == str(name).lower():
            hit = True
            if pct is not None:
                _wpctl("set-volume", str(nid), f"{max(0.0, min(100.0, float(pct))) / 100:.3f}")
            if mute is not None:
                _wpctl("set-mute", str(nid), "1" if mute else "0")
    return hit


def audio_devices():
    dump = _dump()
    cur = _defaults(dump)
    out = {"out": [], "in": []}
    for kind, cls, key in (("out", "Audio/Sink", "sink"), ("in", "Audio/Source", "source")):
        for _, p in _nodes(dump, cls):
            n = p.get("node.name")
            out[kind].append({"id": n, "name": p.get("node.description") or p.get("node.nick") or n, "on": n == cur.get(key)})
    return out


def set_audio_device(dev_id):
    for cls in ("Audio/Sink", "Audio/Source"):
        for o, p in _nodes(_dump(), cls):
            if p.get("node.name") == dev_id:
                _wpctl("set-default", str(o["id"]))
                _DEV["at"] = 0
                return True
    return False


def on_com(fn, *a, **kw):
    return fn(*a, **kw)


# ---------------------------------------------------------------- music (MPRIS)
MPRIS, MP_PATH = "org.mpris.MediaPlayer2.", "/org/mpris/MediaPlayer2"
PLAYER = {"id": None}  # player picked on the phone; None = the one playing


def _mp_names():
    names = gnome.call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames", None, "(as)")[0]
    return [n[len(MPRIS):] for n in names if n.startswith(MPRIS) and n != MPRIS + "playerctld"]


def _mp_props(pid, iface="org.mpris.MediaPlayer2.Player"):
    return gnome.call(MPRIS + pid, MP_PATH, "org.freedesktop.DBus.Properties", "GetAll", GLib.Variant("(s)", (iface,)),
                      "(a{sv})", timeout=1500)[0]


def _current():
    ids = _mp_names()
    if PLAYER["id"] in ids:
        return PLAYER["id"]
    PLAYER["id"] = None
    states = {}
    for pid in ids:
        try:
            states[pid] = _mp_props(pid).get("PlaybackStatus")
        except Exception:
            pass
    return next((p for p, s in states.items() if s == "Playing"), None) or next((p for p, s in states.items() if s == "Paused"), None) \
        or (next(iter(states)) if states else None)


def _identity(pid):
    try:
        return _mp_props(pid, "org.mpris.MediaPlayer2").get("Identity") or pid
    except Exception:
        return pid


def media_info():
    try:
        pid = _current()
        if not pid:
            return None
        p = _mp_props(pid)
        md = p.get("Metadata") or {}
        artist = md.get("xesam:artist") or []
        dur = (md.get("mpris:length") or 0) / 1e6
        pos = (p.get("Position") or 0) / 1e6
        return {"title": md.get("xesam:title") or "", "artist": ", ".join(artist) if isinstance(artist, list) else str(artist),
                "album": md.get("xesam:album") or "", "app": _identity(pid), "playing": p.get("PlaybackStatus") == "Playing",
                "position": min(pos, dur) if dur else pos, "duration": dur}
    except Exception as e:
        return {"error": str(e)}


_ART = {"url": None, "data": None}


def media_art():
    try:
        pid = _current()
        if not pid:
            return None
        url = (_mp_props(pid).get("Metadata") or {}).get("mpris:artUrl")
        if not url:
            return None
        if _ART["url"] != url:
            if url.startswith("file://"):
                path = Path(urllib.request.url2pathname(url[7:]))
                data = path.read_bytes()[:4_000_000] if path.is_file() else None
            elif url.startswith(("http://", "https://")):
                with urllib.request.urlopen(url, timeout=4) as r:
                    data = r.read(4_000_000)
            else:
                data = None
            _ART.update(url=url, data=data)
        if not _ART["data"]:
            return None
        d = _ART["data"]
        kind = "image/png" if d[:4] == b"\x89PNG" else "image/webp" if d[8:12] == b"WEBP" else "image/jpeg"
        return d, kind
    except Exception:
        return None


def media_cmd(cmd, value=None):
    pid = _current()
    if pid:
        try:
            pl = "org.mpris.MediaPlayer2.Player"
            if cmd in ("play", "next", "prev"):
                gnome.call(MPRIS + pid, MP_PATH, pl, {"play": "PlayPause", "next": "Next", "prev": "Previous"}[cmd])
                return True
            if cmd == "seek":
                track = (_mp_props(pid).get("Metadata") or {}).get("mpris:trackid")
                if track:
                    gnome.call(MPRIS + pid, MP_PATH, pl, "SetPosition", GLib.Variant("(ox)", (track, int(float(value) * 1e6))))
                    return True
                return False
        except Exception:
            pass
    if cmd in ("play", "next", "prev"):  # fallback: media keys
        press_combo(cmd)
        return True
    return False


def players():
    cur = _current()
    out = []
    for pid in _mp_names():
        try:
            p = _mp_props(pid)
        except Exception:
            continue
        out.append({"id": pid, "title": (p.get("Metadata") or {}).get("xesam:title") or "", "on": pid == cur,
                    "playing": p.get("PlaybackStatus") == "Playing"})
    return out


def set_player(pid):
    if pid not in _mp_names():
        return False
    PLAYER["id"] = pid
    return True


# ---------------------------------------------------------------- windows (Phone Deck GNOME extension)
EXT = "org.phonedeck.Shell"


def _shell(method, args=None, rtype=None):
    return gnome.call(EXT, "/org/phonedeck/Shell", EXT, method, args, rtype, timeout=2000)


_WCACHE = {"at": 0.0, "data": None}


def _windows():
    """{"windows": [...], "active": id} from the extension (at most every 0.5 s), or None without it."""
    if time.time() - _WCACHE["at"] > 0.5:
        try:
            _WCACHE["data"] = json.loads(_shell("Windows", None, "(s)")[0])
        except Exception:
            _WCACHE["data"] = None
        _WCACHE["at"] = time.time()
    return _WCACHE["data"]


def _pname(pid):
    try:
        p = psutil.Process(pid)
        return p.name(), p.memory_info().rss
    except Exception:
        return None, 0


def list_windows():
    w = _windows()
    if not w:
        return []
    out = []
    for x in w["windows"]:
        name, mem = _pname(x.get("pid") or 0)
        out.append({"hwnd": x["id"], "pid": x.get("pid") or 0, "name": name or x.get("wmclass") or "?",
                    "title": x.get("title") or "", "mem_mb": round(mem / 1048576), "app": x.get("app") or ""})
    return out


def _need_ext():
    raise ValueError("Turn on the Phone Deck GNOME extension for this (see the README)")


def focus_window(wid):
    try:
        ok = _shell("Activate", GLib.Variant("(t)", (int(wid),)), "(b)")[0]
    except GLib.Error:
        _need_ext()
    _WCACHE["at"] = 0
    if not ok:
        raise ValueError("that window is gone")


def close_window(wid):
    try:
        _shell("Close", GLib.Variant("(t)", (int(wid),)), "(b)")
    except GLib.Error:
        _need_ext()
    _WCACHE["at"] = 0


def active_window():
    w = _windows()
    if not w or w.get("active") is None:
        return None
    x = next((x for x in w["windows"] if x["id"] == w["active"]), None)
    if not x:
        return None
    name, _ = _pname(x.get("pid") or 0)
    return {"name": (name or x.get("wmclass") or "").lower(), "title": x.get("title") or ""}


def _same(a, b):
    """Process names; Linux may cut them to 15 letters."""
    a, b = (a or "").lower(), (b or "").lower()
    return bool(a and b) and (a == b or (min(len(a), len(b)) >= 15 and a[:15] == b[:15]))


def _app_window(app, wins):
    for x in wins:
        if app.get("desktop") and x.get("app") == app["desktop"]:
            return x
        if _same(x["name"], app.get("exe")):
            return x
    return None


_PCACHE = [0.0, set()]


def running_apps(apps):
    wins = list_windows()
    if wins or _windows() is not None:
        return [a["name"] for a in apps if _app_window(a, wins)]
    # without the extension: is the program running at all?
    if time.time() - _PCACHE[0] > 3:
        _PCACHE[:] = [time.time(), {(p.info["name"] or "").lower() for p in psutil.process_iter(["name"])}]
    return [a["name"] for a in apps if any(_same(a.get("exe"), n) for n in _PCACHE[1])]


def focus_app(app):
    w = _app_window(app, list_windows())
    if not w:
        return False
    focus_window(w["hwnd"])
    return True


# ---------------------------------------------------------------- apps
def _exe_of(info):
    """The program's process name, from the Exec line of its .desktop file."""
    try:
        exe = info.get_executable() or ""
    except Exception:
        return ""
    base = os.path.basename(exe)
    if base in ("flatpak", "snap", "env", "sh", "bash"):
        return ""
    real = shutil.which(exe) or exe
    try:  # google-chrome-stable is a link to .../chrome
        real = os.path.realpath(real)
    except OSError:
        pass
    return os.path.basename(real)


def _installed():
    out = {}
    for info in Gio.AppInfo.get_all():
        try:
            if info.should_show() and isinstance(info, Gio.DesktopAppInfo):
                out.setdefault(info.get_name(), info)
        except Exception:
            pass
    return dict(sorted(out.items(), key=lambda kv: kv[0].lower()))


def installed_names():
    return list(_installed())


def installed_app(name):
    info = _installed().get(name)
    return _entry(info) if info else None


def app_cmd(cmd):
    return cmd


_ICON_CACHE, _THEMES = {}, {}


def _theme_index(theme):
    """{icon name: best file} for one icon theme."""
    if theme not in _THEMES:
        found = {}
        bases = [Path.home() / ".local/share/icons", Path.home() / ".icons"] + \
                [Path(d) / "icons" for d in (os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":") if d]
        for b in bases:
            root = b / theme
            if not root.is_dir():
                continue
            for d, _, files in os.walk(root):
                if "apps" not in d and theme != "hicolor":
                    continue
                m = re.search(r"(\d+)x\d+|/(\d+)(?:/|$)", d)
                size = 999 if "scalable" in d else int(next(g for g in m.groups() if g)) if m else 0
                for f in files:
                    stem, ext = os.path.splitext(f)
                    if ext in (".png", ".svg") and (size > found.get(stem, (0, ""))[0]):
                        found[stem] = (size, os.path.join(d, f))
        _THEMES[theme] = {k: v[1] for k, v in found.items()}
    return _THEMES[theme]


def _icon_file(icon):
    if isinstance(icon, Gio.FileIcon):
        return icon.get_file().get_path()
    if not isinstance(icon, Gio.ThemedIcon):
        return None
    names = icon.get_names()
    for n in names:
        if os.path.isabs(n) and os.path.isfile(n):
            return n
    try:
        cur = Gio.Settings.new("org.gnome.desktop.interface").get_string("icon-theme")
    except Exception:
        cur = None
    for theme in [t for t in (cur, "hicolor", "Adwaita") if t]:
        idx = _theme_index(theme)
        for n in names:
            if n in idx:
                return idx[n]
    for n in names:
        for ext in (".png", ".svg", ".xpm"):
            p = Path("/usr/share/pixmaps") / (n + ext)
            if p.is_file():
                return str(p)
    return None


def app_icon_png(app, n=96):
    key = app.get("desktop") or app.get("iconfile")
    if not key:
        return None
    if key not in _ICON_CACHE:
        png = None
        try:
            gi.require_version("GdkPixbuf", "2.0")
            from gi.repository import GdkPixbuf
            path = app.get("iconfile")
            if not path:
                info = Gio.DesktopAppInfo.new(app["desktop"])
                path = info and info.get_icon() and _icon_file(info.get_icon())
            if path:
                pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, n, n, True)
                ok, png = pb.save_to_bufferv("png", [], [])
                png = bytes(png) if ok else None
        except Exception:
            png = None
        _ICON_CACHE[key] = png
    return _ICON_CACHE[key]


# ---------------------------------------------------------------- brightness
GSD_POWER = ("org.gnome.SettingsDaemon.Power", "/org/gnome/SettingsDaemon/Power", "org.gnome.SettingsDaemon.Power.Screen")


def brightness_get():
    try:
        v = gnome.get_prop(*GSD_POWER, "Brightness")
        return int(v) if v is not None and int(v) >= 0 else None
    except Exception:
        pass
    try:
        out = subprocess.run(["brightnessctl", "-m"], capture_output=True, text=True, timeout=2).stdout
        return int(out.split(",")[3].rstrip("%"))
    except Exception:
        return None


def brightness_set(v):
    v = max(5, min(100, int(v)))
    try:
        gnome.set_prop(*GSD_POWER, "Brightness", GLib.Variant("i", v))
        return True
    except Exception:
        pass
    try:
        return subprocess.run(["brightnessctl", "set", f"{v}%"], capture_output=True, timeout=2).returncode == 0
    except Exception:
        return False


# ---------------------------------------------------------------- system
def run_shell(cmd):
    subprocess.Popen(os.path.expandvars(cmd), shell=True, cwd=str(Path.home()), start_new_session=True,
                     stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)


def open_uri(target):
    subprocess.Popen(["xdg-open", str(target)], start_new_session=True, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)


def run_script(path):
    cmd = ["bash", str(path)] if path.suffix == ".sh" or not os.access(path, os.X_OK) else [str(path)]
    term = next((t for t in ("gnome-terminal", "ptyxis", "kgx", "konsole", "xterm") if shutil.which(t)), None)
    if term in ("gnome-terminal", "ptyxis", "kgx"):
        cmd = [term, "--"] + cmd
    elif term:
        cmd = [term, "-e"] + cmd
    subprocess.Popen(cmd, cwd=str(path.parent), start_new_session=True, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL)


def set_clipboard(text):
    try:
        return _with_input(lambda s: s.set_clipboard(text))
    except Exception:
        if shutil.which("wl-copy"):
            subprocess.run(["wl-copy"], input=text.encode(), timeout=3)
        elif shutil.which("xclip"):
            subprocess.run(["xclip", "-selection", "clipboard"], input=text.encode(), timeout=3)
        else:
            raise


def get_clipboard():
    try:
        return _with_input(lambda s: s.get_clipboard())
    except Exception:
        for cmd in (["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"]):
            if shutil.which(cmd[0]):
                return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout
        raise


def beep():
    sound = next((s for s in ("/usr/share/sounds/freedesktop/stereo/complete.oga",
                              "/usr/share/sounds/freedesktop/stereo/bell.oga") if os.path.isfile(s)), None)
    if shutil.which("notify-send"):
        subprocess.Popen(["notify-send", "-a", "Phone Deck", "Timer", "Time is up"], stdout=DEVNULL, stderr=DEVNULL)
    for _ in range(3):
        if sound and shutil.which("pw-play"):
            subprocess.run(["pw-play", sound], stdout=DEVNULL, stderr=DEVNULL, timeout=10)
        elif shutil.which("canberra-gtk-play"):
            subprocess.run(["canberra-gtk-play", "-i", "complete"], stdout=DEVNULL, stderr=DEVNULL, timeout=10)
        else:
            print("\a", end="", flush=True)
            time.sleep(0.6)


_SHUTDOWN = {"job": None}


def power(cmd):
    if cmd == "lock":
        subprocess.Popen(["loginctl", "lock-session"])
    elif cmd == "sleep":
        subprocess.Popen(["systemctl", "suspend"])
    elif cmd in ("shutdown", "restart"):
        if _SHUTDOWN["job"]:
            _SHUTDOWN["job"].cancel()
        j = threading.Timer(5, lambda: subprocess.Popen(["systemctl", "poweroff" if cmd == "shutdown" else "reboot"]))
        j.daemon = True
        _SHUTDOWN["job"] = j
        j.start()
    elif cmd == "cancel":
        if _SHUTDOWN["job"]:
            _SHUTDOWN["job"].cancel()
            _SHUTDOWN["job"] = None
    elif cmd == "screen_off":
        try:
            gnome.set_prop("org.gnome.Mutter.DisplayConfig", "/org/gnome/Mutter/DisplayConfig",
                           "org.gnome.Mutter.DisplayConfig", "PowerSaveMode", GLib.Variant("i", 3))
        except Exception:
            gnome.call("org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver", "SetActive",
                       GLib.Variant("(b)", (True,)))
    else:
        raise ValueError("unknown power command")


def rename_new(src, dest):
    """Like a rename, but never overwrites: FileExistsError instead."""
    os.link(src, dest)
    os.unlink(src)


def network_warnings():
    out = []
    try:
        if subprocess.run(["systemctl", "is-active", "--quiet", "ufw"]).returncode == 0 and not Path(__file__).with_name(".ufw-ok").exists():
            out.append("The ufw firewall is on. If the phone cannot load the page, allow the port once:\n"
                       "      sudo ufw allow from 192.168.0.0/16 to any port 8765 proto tcp\n"
                       "    (start-deck.sh offers to do this for you).")
    except Exception:
        pass
    return out


def tips():
    out = []
    if not gnome.available():
        out.append("The screen, mouse, keyboard and touch need GNOME (Wayland or X11); this desktop is not GNOME.")
    if not shutil.which("gst-launch-1.0"):
        out.append("Tip: for the live screen, run:  sudo apt install gstreamer1.0-tools gstreamer1.0-pipewire gstreamer1.0-plugins-ugly")
    try:
        _shell("Windows", None, "(s)")
    except Exception:
        out.append("Tip: for the window list and smart actions, turn on the Phone Deck GNOME extension:\n"
                   "      gnome-extensions enable phonedeck@phonedeck.local   (log out and in first if it is not found)")
    return out


def skip_iface(name):
    return name.startswith(("docker", "br-", "veth", "virbr", "lo"))


# ---------------------------------------------------------------- screen
class Grabber:
    """The screen as raw pictures, for the light screen and screenshots: a GStreamer pipe that runs only
    while a phone is looking."""

    def __init__(self):
        self.lock, self.cond = threading.Lock(), threading.Condition()
        self.cast, self.proc, self.last, self.seq, self.used, self.size = None, None, None, 0, 0.0, (0, 0)

    def latest(self, newer_than=-1, wait=1.0):
        with self.lock:
            self.used = time.time()
            if self.proc is None or self.proc.poll() is not None:
                self._start()
        end = time.time() + wait
        with self.cond:
            while self.seq <= newer_than or self.last is None:
                left = end - time.time()
                if left <= 0 or not self.cond.wait(left):
                    break
            return self.last, self.size, self.seq

    def _start(self):
        if self.cast is None or not self.cast.alive:
            if self.cast:
                self.cast.stop()
            self.cast = gnome.Cast(cursor=1)
        W, H = self.cast.size
        k = min(1.0, 2560 / W)
        w, h = int(W * k) // 4 * 4, int(H * k) // 2 * 2
        self.size, self.last = (w, h), None
        self.proc = subprocess.Popen(
            ["gst-launch-1.0", "-q", "pipewiresrc", f"path={self.cast.node}", "keepalive-time=250", "always-copy=true", "!",
             "videorate", "max-rate=30", "!", "videoconvert", "!", "videoscale", "!",
             f"video/x-raw,format=BGRx,width={w},height={h}", "!", "fdsink", "fd=1"],
            stdin=DEVNULL, stdout=subprocess.PIPE, stderr=DEVNULL, bufsize=0)
        threading.Thread(target=self._read, args=(self.proc, w * h * 4), daemon=True).start()

    def _read(self, proc, n):
        f = proc.stdout
        while True:
            buf = bytearray()
            while len(buf) < n:
                b = f.read(n - len(buf))
                if not b:
                    break
                buf += b
            if len(buf) < n:
                break
            with self.cond:
                self.last, self.seq = bytes(buf), self.seq + 1
                self.cond.notify_all()
            if time.time() - self.used > 10:  # nobody is looking any more
                break
        proc.kill()
        proc.wait()
        with self.lock:
            if self.proc is proc:
                self.proc = None
                if self.cast:
                    self.cast.stop()
                    self.cast = None


GRAB = Grabber()


class _Viewer:
    def __init__(self):
        self.lock, self.last, self.seq, self.used = threading.Lock(), None, 0, 0.0


_VIEWERS, _VLOCK = {}, threading.Lock()


def frame(sid, x, y, zoom, width, quality=62, fresh=False, wait=0.8):
    """(jpeg or None, number), like on Windows: waits up to `wait` seconds for a picture that changed."""
    from PIL import Image
    with _VLOCK:
        v = _VIEWERS.setdefault(sid, _Viewer())
        v.used = time.time()
        for k in [k for k, o in _VIEWERS.items() if time.time() - o.used > 60]:
            del _VIEWERS[k]
    end = time.time() + wait
    with v.lock:
        if fresh:
            v.last = None
        gseq = -1
        while True:
            raw, (W, H), gseq = GRAB.latest(gseq, max(0.05, end - time.time()))
            if raw is None:
                raise OSError("screen not available")
            z = max(1.0, min(5.0, zoom))
            sw, sh = int(W / z), int(H / z)
            sx, sy = int(max(0, min(1, x)) * (W - sw)), int(max(0, min(1, y)) * (H - sh))
            w = max(320, min(3840, int(width), sw if z > 1 else W))
            w -= w % 4
            tag = (zlib.adler32(raw), w, sx, sy, sw)
            if tag != v.last:
                break
            if time.time() > end:
                return None, v.seq
        v.last = tag
        v.seq += 1
        seq = v.seq
    img = Image.frombuffer("RGB", (W, H), raw, "raw", "BGRX", 0, 1)
    if (sx, sy, sw, sh) != (0, 0, W, H):
        img = img.crop((sx, sy, sx + sw, sy + sh))
    h = round(w * sh / sw)
    if (w, h) != img.size:
        img = img.resize((w, h), Image.BILINEAR)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=max(25, min(85, quality)))
    return b.getvalue(), seq


def screenshot_png():
    from PIL import Image
    raw, (W, H), _ = GRAB.latest(-1, 5)
    if raw is None:
        raise OSError("screen not available")
    b = io.BytesIO()
    Image.frombuffer("RGB", (W, H), raw, "raw", "BGRX", 0, 1).save(b, "PNG")
    return b.getvalue()


MUX = ["h264parse", "!", "mp4mux", "fragment-duration=1", "streamable=true", "!", "fdsink", "fd=1"]
ENCODERS = [
    ["videoconvert", "!", "video/x-raw,format=NV12", "!", "vah264enc", "rate-control=cbr", "bitrate={kbit}",
     "key-int-max=120", "b-frames=0", "target-usage=7"],
    ["videoconvert", "!", "video/x-raw,format=I420", "!", "x264enc", "tune=zerolatency", "speed-preset=ultrafast",
     "bitrate={kbit}", "vbv-buf-capacity=120", "key-int-max=120", "bframes=0", "!", "video/x-h264,profile=constrained-baseline"],
    ["videoconvert", "!", "video/x-raw,format=I420", "!", "openh264enc", "bitrate={bits}", "rate-control=bitrate",
     "gop-size=120", "complexity=low"],
]


class VideoSource:
    """GNOME casts the screen into PipeWire; GStreamer packs it as H.264 in fragmented MP4, one piece per picture."""
    encoders = ENCODERS

    def __init__(self):
        self.cast = None

    def missing(self):
        return None if shutil.which("gst-launch-1.0") else "no gstreamer"

    def start(self, enc, height, kbit):
        if self.cast is None or not self.cast.alive:
            if self.cast:
                self.cast.stop()
            self.cast = gnome.Cast(cursor=1)
        W, H = self.cast.size
        scale = []
        if height < H:
            scale = ["videoscale", "method=bilinear", "!", f"video/x-raw,width={round(W * height / H / 2) * 2},height={height}", "!"]
        enc = [a.format(kbit=kbit, bits=kbit * 1000) for a in enc]
        return subprocess.Popen(
            ["gst-launch-1.0", "-q", "pipewiresrc", f"path={self.cast.node}", "keepalive-time=500", "do-timestamp=true",
             "always-copy=true", "!", "videorate", "max-rate=60", "!", *scale, *enc, "!", *MUX],
            stdin=DEVNULL, stdout=subprocess.PIPE, stderr=DEVNULL, bufsize=0)

    def close(self):
        if self.cast:
            self.cast.stop()
            self.cast = None


def pointer():
    """The pointer is drawn into the picture by GNOME itself, so the phone draws none."""
    return [0, 0, 0]


# ---------------------------------------------------------------- notifications
_NOTE_BUS = None


def watch_notifications(add):
    """Calls add(app, title, body) for every notification shown in this session.

    It listens on the session bus as a monitor, the way dbus-monitor does: apps keep sending their
    notifications to GNOME as before, the deck only reads a copy. Both kinds are read: the classic
    org.freedesktop.Notifications (Chrome, Slack, notify-send...) and GNOME's org.gtk.Notifications
    (GNOME apps and Flatpak apps).
    """
    global _NOTE_BUS
    addr = Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION, None)
    con = Gio.DBusConnection.new_for_address_sync(
        addr, Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION, None, None)

    def nice(app_id):
        info = _desktop(app_id + ".desktop")
        return info.get_name() if info else app_id.rsplit(".", 1)[-1]

    def seen(_con, msg, incoming, *_):
        if not incoming or msg.get_message_type() != Gio.DBusMessageType.METHOD_CALL:
            return msg  # replies to our own BecomeMonitor call
        try:
            iface, member, body = msg.get_interface(), msg.get_member(), msg.get_body()
            if iface == "org.freedesktop.Notifications" and member == "Notify":
                app, _rid, _icon, title, text, _acts, hints, _t = body.unpack()
                if not hints.get("transient"):
                    add(app or "PC", title, text)
            elif iface == "org.gtk.Notifications" and member == "AddNotification":
                app_id, _nid, n = body.unpack()
                add(nice(app_id), n.get("title", ""), n.get("body", ""))
        except Exception:
            pass
        return None  # a monitor only watches: never answer the call

    con.add_filter(seen)
    rules = ["type='method_call',interface='org.freedesktop.Notifications',member='Notify'",
             "type='method_call',interface='org.gtk.Notifications',member='AddNotification'"]
    con.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus.Monitoring", "BecomeMonitor",
                  GLib.Variant("(asu)", (rules, 0)), None, Gio.DBusCallFlags.NONE, 5000, None)
    _NOTE_BUS = con
