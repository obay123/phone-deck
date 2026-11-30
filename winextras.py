"""Windows helpers for Phone Deck: app icons and screen brightness."""
import ctypes
import ctypes.wintypes as wt
import os
import shutil
import struct
import winreg
import zlib
from pathlib import Path


# ---------------------------------------------------------------- finding programs
def app_target(cmd):
    """'start "" X' -> X"""
    x = os.path.expandvars(cmd).strip()
    if x.lower().startswith('start ""'):
        x = x[8:].strip()
    return x[1:].split('"')[0] if x.startswith('"') else x


_EXE_CACHE = {}


def app_exe(cmd):
    if cmd not in _EXE_CACHE:
        _EXE_CACHE[cmd] = _find_exe(app_target(cmd))
    return _EXE_CACHE[cmd]


def _find_exe(t):
    win = os.environ.get("SystemRoot", r"C:\Windows")
    if t.lower().startswith("ms-settings:"):
        t = win + r"\ImmersiveControlPanel\SystemSettings.exe"
    if "://" in t or not t:
        return None
    if t.lower() in ("explorer", "explorer.exe"):
        return win + r"\explorer.exe"
    if os.path.isfile(t) and t.lower().endswith(".exe"):
        return t
    base = t if t.lower().endswith(".exe") else t + ".exe"
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            v = winreg.QueryValue(root, "Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\" + base).strip('"')
            if os.path.isfile(v):
                return v
        except OSError:
            pass
    w = shutil.which(t)
    if w and w.lower().endswith((".cmd", ".bat")):  # VS Code: bin\code.cmd -> Code.exe
        c = Path(w).parent.parent / (Path(w).stem + ".exe")
        return str(c) if c.is_file() else None
    return w if w and w.lower().endswith(".exe") else None


# ---------------------------------------------------------------- icons
def _png(w, h, rgba):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    rows = b"".join(b"\0" + rgba[y * w * 4:(y + 1) * w * 4] for y in range(h))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


class _BMI(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("planes", wt.WORD), ("bits", wt.WORD),
                ("comp", wt.DWORD), ("img", wt.DWORD), ("x", wt.LONG), ("y", wt.LONG), ("used", wt.DWORD),
                ("imp", wt.DWORD), ("colors", wt.DWORD * 3)]


def exe_icon(path, n=96):
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.PrivateExtractIconsW.argtypes = [wt.LPCWSTR, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p,
                                       ctypes.c_void_p, wt.UINT, wt.UINT]
    u.DrawIconEx.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, wt.HICON, ctypes.c_int, ctypes.c_int,
                             wt.UINT, wt.HBRUSH, wt.UINT]
    u.DestroyIcon.argtypes = [wt.HICON]
    g.CreateCompatibleDC.argtypes, g.CreateCompatibleDC.restype = [wt.HDC], wt.HDC
    g.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, wt.UINT, ctypes.c_void_p, wt.HANDLE, wt.DWORD]
    g.CreateDIBSection.restype = wt.HBITMAP
    g.SelectObject.argtypes, g.SelectObject.restype = [wt.HDC, wt.HGDIOBJ], wt.HGDIOBJ
    g.DeleteObject.argtypes, g.DeleteDC.argtypes = [wt.HGDIOBJ], [wt.HDC]
    icon, iid = wt.HICON(), wt.UINT()
    if u.PrivateExtractIconsW(path, 0, n, n, ctypes.byref(icon), ctypes.byref(iid), 1, 0) != 1 or not icon:
        return None
    dc = g.CreateCompatibleDC(None)
    bmi, bits = _BMI(size=40, w=n, h=-n, planes=1, bits=32), ctypes.c_void_p()
    bmp = g.CreateDIBSection(dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    old = g.SelectObject(dc, bmp)
    try:
        u.DrawIconEx(dc, 0, 0, icon, n, n, 0, None, 3)
        px = bytearray(ctypes.string_at(bits, n * n * 4))
    finally:
        g.SelectObject(dc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(dc)
        u.DestroyIcon(icon)
    no_alpha = not any(px[3::4])  # very old icons carry no alpha
    for i in range(0, len(px), 4):
        b, gr, r, a = px[i:i + 4]
        if no_alpha:
            a = 255 if (b or gr or r) else 0
        elif 0 < a < 255:  # un-premultiply
            b, gr, r = min(255, b * 255 // a), min(255, gr * 255 // a), min(255, r * 255 // a)
        px[i:i + 4] = bytes((r, gr, b, a))
    return _png(n, n, bytes(px))


_ICON_CACHE = {}


def _icon(exe):
    if not exe:
        return None
    if exe not in _ICON_CACHE:
        try:
            _ICON_CACHE[exe] = exe_icon(exe)
        except Exception:
            _ICON_CACHE[exe] = None
    return _ICON_CACHE[exe]


# ---------------------------------------------------------------- brightness (call on the COM thread)
def _wmi():
    import comtypes.client
    return comtypes.client.CoGetObject("winmgmts:\\\\.\\root\\wmi", dynamic=True)


def brightness_get():
    try:
        for x in _wmi().ExecQuery("SELECT * FROM WmiMonitorBrightness"):
            return int(x.Properties_.Item("CurrentBrightness").Value)
    except Exception:
        pass
    return None


def brightness_set(v):
    for x in _wmi().ExecQuery("SELECT * FROM WmiMonitorBrightnessMethods"):
        p = x.Methods_.Item("WmiSetBrightness").InParameters.SpawnInstance_()
        p.Properties_.Item("Timeout").Value = 0
        p.Properties_.Item("Brightness").Value = max(5, min(100, int(v)))
        x.ExecMethod_("WmiSetBrightness", p)
        return True
    return False


# ---------------------------------------------------------------- Start menu (call on the COM thread)
_SKIP = ("uninstall", "read me", "readme", "release notes", "manual", "documentation", "what is new", "faq", "website")


def start_menu():
    """{name: path of the .lnk} for installed programs."""
    out = {}
    for root in (os.environ.get("ProgramData", ""), os.environ.get("APPDATA", "")):
        base = Path(root) / "Microsoft/Windows/Start Menu/Programs"
        for f in base.rglob("*.lnk"):
            if not any(k in f.stem.lower() for k in _SKIP):
                out[f.stem] = str(f)
    return dict(sorted(out.items(), key=lambda kv: kv[0].lower()))


def read_lnk(path):
    """(exe used to detect a running window, file holding the icon)"""
    import re
    import comtypes.client
    sc = comtypes.client.CreateObject("WScript.Shell", dynamic=True).CreateShortcut(path)
    exe = os.path.expandvars(sc.TargetPath or "")
    m = re.search(r"--processStart\s+\"?([^\"\s]+\.exe)", sc.Arguments or "", re.I)
    icon = os.path.expandvars((sc.IconLocation or "").rsplit(",", 1)[0].strip().strip('"'))
    if not (icon.lower().endswith((".exe", ".ico")) and os.path.isfile(icon)):
        icon = exe
    return (m.group(1) if m else exe), icon


def app_exe_of(app):
    return app.get("exe") or app_exe(app["cmd"])


def app_icon_png(app):
    return _icon(app.get("iconfile") or app_exe(app["cmd"]))
