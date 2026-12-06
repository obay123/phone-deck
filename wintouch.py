"""Windows touch injection and fast screen capture for Phone Deck."""
import ctypes
import ctypes.wintypes as wt
import io
import queue
import threading
import time
import zlib

u = ctypes.WinDLL("user32", use_last_error=True)
g = ctypes.WinDLL("gdi32", use_last_error=True)


def dpi_aware():
    """Real pixels, so touches land exactly where the picture shows them."""
    try:
        u.SetProcessDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        pass


AREA = None  # (left, top, width, height) of the screen the phone shows; None = the main screen


def screen_size():
    return (AREA[2], AREA[3]) if AREA else (u.GetSystemMetrics(0), u.GetSystemMetrics(1))


def origin():
    return (AREA[0], AREA[1]) if AREA else (0, 0)


# ---------------------------------------------------------------- touch
class POINTER_INFO(ctypes.Structure):
    _fields_ = [("pointerType", ctypes.c_uint32), ("pointerId", ctypes.c_uint32), ("frameId", ctypes.c_uint32),
                ("pointerFlags", ctypes.c_uint32), ("sourceDevice", wt.HANDLE), ("hwndTarget", wt.HWND),
                ("ptPixelLocation", wt.POINT), ("ptHimetricLocation", wt.POINT),
                ("ptPixelLocationRaw", wt.POINT), ("ptHimetricLocationRaw", wt.POINT),
                ("dwTime", wt.DWORD), ("historyCount", ctypes.c_uint32), ("InputData", ctypes.c_int32),
                ("dwKeyStates", wt.DWORD), ("PerformanceCount", ctypes.c_uint64), ("ButtonChangeType", ctypes.c_int32)]


class POINTER_TOUCH_INFO(ctypes.Structure):
    _fields_ = [("pointerInfo", POINTER_INFO), ("touchFlags", ctypes.c_uint32), ("touchMask", ctypes.c_uint32),
                ("rcContact", wt.RECT), ("rcContactRaw", wt.RECT), ("orientation", ctypes.c_uint32),
                ("pressure", ctypes.c_uint32)]


DOWN, UPDATE, UP = 0x10000 | 2 | 4, 0x20000 | 2 | 4, 0x40000
MAX_FINGERS = 5


class Touch:
    """Takes full finger states [(id, x, y)] (fractions of the screen) and plays them as real touches."""

    def __init__(self):
        self.q = queue.Queue(maxsize=500)
        self.error = None
        self.ready = threading.Event()
        threading.Thread(target=self._run, daemon=True, name="touch").start()

    def put(self, fingers):
        self.ready.wait(3)
        if self.error:
            raise OSError(self.error)
        clean = {}
        for f in fingers[:MAX_FINGERS]:
            x, y = float(f[1]), float(f[2])
            if not (x == x and y == y):  # NaN
                raise ValueError("bad position")
            clean[int(f[0]) % 1000] = (max(0.0, min(1.0, x)), max(0.0, min(1.0, y)))
        self.q.put(clean, timeout=1)

    def _frame(self, items):
        arr = (POINTER_TOUCH_INFO * len(items))()
        for c, (slot, x, y, flags) in zip(arr, items):
            c.pointerInfo.pointerType = 2  # PT_TOUCH
            c.pointerInfo.pointerId = slot
            c.pointerInfo.pointerFlags = flags
            c.pointerInfo.ptPixelLocation = wt.POINT(x, y)
            c.touchMask = 1 | 2 | 4
            c.rcContact = wt.RECT(x - 4, y - 4, x + 4, y + 4)
            c.orientation, c.pressure = 90, 512
        return bool(u.InjectTouchInput(len(items), arr))

    def _run(self):
        u.InitializeTouchInjection.argtypes = [ctypes.c_uint32, wt.DWORD]
        u.InjectTouchInput.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
        if not u.InitializeTouchInjection(MAX_FINGERS, 1):
            self.error = f"touch is not available (Windows error {ctypes.get_last_error()})"
        self.ready.set()
        if self.error:
            return
        down = {}  # finger id -> [slot, x, y]
        last_msg = time.time()
        while True:
            try:
                want = self.q.get(timeout=0.04 if down else None)
                last_msg = time.time()
            except queue.Empty:
                # Windows drops a touch that is not refreshed; a phone that vanished must not hold it
                want = {} if time.time() - last_msg > 1.5 else None
            W, H = screen_size()
            ox, oy = origin()
            items, new = [], {}
            if want is None:
                items = [(s, x, y, UPDATE) for s, x, y in down.values()]
                new = down
            else:
                for fid, (fx, fy) in want.items():
                    x, y = ox + min(W - 1, round(fx * W)), oy + min(H - 1, round(fy * H))
                    if fid in down:
                        new[fid] = [down[fid][0], x, y]
                        items.append((down[fid][0], x, y, UPDATE))
                for fid, (s, x, y) in down.items():
                    if fid not in want:
                        items.append((s, x, y, UP))
                used = {i[0] for i in items}
                for fid, (fx, fy) in want.items():
                    if fid not in down:
                        s = next((n for n in range(MAX_FINGERS) if n not in used), None)
                        if s is None:
                            continue
                        used.add(s)
                        x, y = ox + min(W - 1, round(fx * W)), oy + min(H - 1, round(fy * H))
                        new[fid] = [s, x, y]
                        items.append((s, x, y, DOWN))
            if items:
                ok = self._frame(items)
                if not ok and ctypes.get_last_error() == 21:  # too fast: wait and play it again
                    time.sleep(0.002)
                    ok = self._frame(items)
                if not ok:
                    new = {}  # Windows already dropped these touches
                time.sleep(0.004)
            down = new


_TOUCH, _LOCK = None, threading.Lock()


def touch(fingers):
    global _TOUCH
    with _LOCK:
        if _TOUCH is None:
            _TOUCH = Touch()
    _TOUCH.put(fingers)


# ---------------------------------------------------------------- screen
class BMI(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("w", wt.LONG), ("h", wt.LONG), ("planes", wt.WORD), ("bits", wt.WORD),
                ("comp", wt.DWORD), ("img", wt.DWORD), ("x", wt.LONG), ("y", wt.LONG), ("used", wt.DWORD),
                ("imp", wt.DWORD), ("colors", wt.DWORD * 3)]


u.GetDC.argtypes, u.GetDC.restype = [wt.HWND], wt.HDC
u.ReleaseDC.argtypes = [wt.HWND, wt.HDC]
g.CreateCompatibleDC.argtypes, g.CreateCompatibleDC.restype = [wt.HDC], wt.HDC
g.CreateDIBSection.argtypes = [wt.HDC, ctypes.c_void_p, wt.UINT, ctypes.c_void_p, wt.HANDLE, wt.DWORD]
g.CreateDIBSection.restype = wt.HBITMAP
g.SelectObject.argtypes, g.SelectObject.restype = [wt.HDC, wt.HGDIOBJ], wt.HGDIOBJ
g.DeleteObject.argtypes, g.DeleteDC.argtypes = [wt.HGDIOBJ], [wt.HDC]
g.SetStretchBltMode.argtypes = [wt.HDC, ctypes.c_int]
g.SetBrushOrgEx.argtypes = [wt.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
g.StretchBlt.argtypes = [wt.HDC] + [ctypes.c_int] * 4 + [wt.HDC] + [ctypes.c_int] * 4 + [wt.DWORD]


def grab(x=0.0, y=0.0, zoom=1.0, width=1280):
    """(raw BGRX bytes, w, h) of the main screen, cropped and scaled by Windows itself."""
    W, H = screen_size()
    zoom = max(1.0, min(5.0, zoom))
    sw, sh = int(W / zoom), int(H / zoom)
    sx, sy = int(max(0, min(1, x)) * (W - sw)) + origin()[0], int(max(0, min(1, y)) * (H - sh)) + origin()[1]
    w = max(320, min(3840, int(width), sw if zoom > 1 else W))
    w -= w % 4
    h = round(w * sh / sw)
    scr = u.GetDC(None)
    dc = g.CreateCompatibleDC(scr)
    bmi, bits = BMI(size=40, w=w, h=-h, planes=1, bits=32), ctypes.c_void_p()
    bmp = g.CreateDIBSection(dc, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    old = g.SelectObject(dc, bmp)
    try:
        g.SetStretchBltMode(dc, 4)  # HALFTONE
        g.SetBrushOrgEx(dc, 0, 0, None)
        if not g.StretchBlt(dc, 0, 0, w, h, scr, sx, sy, sw, sh, 0x00CC0020 | 0x40000000):
            raise OSError("screen not available")
        raw = ctypes.string_at(bits, w * h * 4)
    finally:
        g.SelectObject(dc, old)
        g.DeleteObject(bmp)
        g.DeleteDC(dc)
        u.ReleaseDC(None, scr)
    return raw, w, h, (sx, sy, sw, sh)


class _Viewer:
    def __init__(self):
        self.lock, self.last, self.seq, self.used = threading.Lock(), None, 0, 0.0


_VIEWERS = {}


def frame(sid, x, y, zoom, width, quality=62, fresh=False, wait=0.8):
    """(jpeg or None, number). A phone keeps two requests open: the capture is taken in turns,
    packing and sending overlap. Waits up to `wait` seconds for a picture that changed."""
    from PIL import Image, ImageDraw
    with _LOCK:
        v = _VIEWERS.setdefault(sid, _Viewer())
        v.used = time.time()
        for k in [k for k, o in _VIEWERS.items() if time.time() - o.used > 60]:
            del _VIEWERS[k]
    end = time.time() + wait
    with v.lock:
        if fresh:
            v.last = None
        while True:
            t = time.time()
            raw, w, h, (sx, sy, sw, sh) = grab(x, y, zoom, width)
            pt = wt.POINT()
            u.GetCursorPos(ctypes.byref(pt))
            tag = (zlib.adler32(raw), pt.x, pt.y, w, sx, sy, sw)
            if tag != v.last:
                break
            if time.time() > end:
                return None, v.seq
            time.sleep(max(0.005, 0.033 - (time.time() - t)))
        v.last = tag
        v.seq += 1
        seq = v.seq
    img = Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1).copy()
    cx, cy = (pt.x - sx) * w / sw, (pt.y - sy) * h / sh
    if 0 <= cx <= w and 0 <= cy <= h:
        ImageDraw.Draw(img).ellipse((cx - 6, cy - 6, cx + 6, cy + 6), outline=(255, 159, 67), width=2)
    b = io.BytesIO()
    img.save(b, "JPEG", quality=max(25, min(85, quality)))
    return b.getvalue(), seq


def screenshot_png():
    from PIL import Image
    raw, w, h, _ = grab(0, 0, 1, screen_size()[0])
    b = io.BytesIO()
    Image.frombuffer("RGB", (w, h), raw, "raw", "BGRX", 0, 1).save(b, "PNG")
    return b.getvalue()
