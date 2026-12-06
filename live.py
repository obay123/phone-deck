"""Live video of the screen and instant input for Phone Deck, over WebSockets.

Video: ffmpeg copies the screen on the graphics card (Desktop Duplication) and packs it as H.264 with the
hardware encoder. One small MP4 piece per picture goes to the phone, which answers each one; when Wi-Fi is
slow the answers are late, ffmpeg waits, and pictures are skipped instead of arriving late.
"""
import base64
import ctypes
import ctypes.wintypes as wt
import hashlib
import json
import secrets
import shutil
import socket
import struct
import subprocess
import threading
import time

NO_WINDOW = 0x08000000
OUTPUT = {"idx": 0, "area": None}  # which screen the phone shows (second monitor)
LEVELS = [(1080, 8000), (1080, 5000), (720, 3000), (720, 1500)]  # height, kbit/s
WINDOW = 7       # pictures on the way at most (about 120 ms)
MAX_VIEWERS = 2
_viewers, _vlock = 0, threading.Lock()
_encoder = None
STATS = {}


# ---------------------------------------------------------------- websocket
class Gone(Exception):
    pass


class WS:
    def __init__(self, h):
        key = h.headers.get("Sec-WebSocket-Key") or ""
        acc = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
        h.close_connection = True
        h.send_response(101)
        h.send_header("Upgrade", "websocket")
        h.send_header("Connection", "Upgrade")
        h.send_header("Sec-WebSocket-Accept", acc)
        h.end_headers()
        h.close_connection = True
        self.sock, self.r, self.lock = h.connection, h.rfile, threading.Lock()

    def _read(self, n):
        b = self.r.read(n)
        if len(b) != n:
            raise Gone
        return b

    def _msg(self, limit):
        """(opcode, data) of the next text or binary message. Browsers send big ones (a camera picture
        handed over as a Blob) in several pieces: the pieces are joined here."""
        try:
            whole, kind = None, 0
            while True:
                a, b = self._read(2)
                n = b & 127
                if n == 126:
                    n = struct.unpack(">H", self._read(2))[0]
                elif n == 127:
                    n = struct.unpack(">Q", self._read(8))[0]
                if not b & 128 or n > limit:  # unmasked or too big
                    raise Gone
                m = self._read(4)
                d = self._read(n)
                if n:
                    d = (int.from_bytes(d, "big") ^ int.from_bytes((m * (n // 4 + 1))[:n], "big")).to_bytes(n, "big")
                op, last = a & 15, a & 128
                if op >= 8:  # ping, pong and close may come between the pieces of a message
                    if op == 9:
                        self._send(10, d)
                    elif op == 8:
                        raise Gone
                    continue
                if op in (1, 2):
                    if whole is not None:  # a new message before the last one ended
                        raise Gone
                    if last:
                        return op, d
                    whole, kind = bytearray(d), op
                elif op == 0 and whole is not None:  # the next piece
                    whole += d
                    if len(whole) > limit:
                        raise Gone
                    if last:
                        return kind, bytes(whole)
                else:
                    raise Gone
        except (OSError, ValueError):
            raise Gone

    def recv(self):
        """Next text message."""
        op, d = self._msg(65536)
        return d.decode("utf-8", "replace") if op == 1 else ""

    def recv_bytes(self, limit=4_000_000):
        """Next binary message (b"" for a text one)."""
        op, d = self._msg(limit)
        return d if op == 2 else b""

    def _send(self, op, d):
        n = len(d)
        if n < 126:
            head = bytes([128 | op, n])
        elif n < 65536:
            head = bytes([128 | op, 126]) + struct.pack(">H", n)
        else:
            head = bytes([128 | op, 127]) + struct.pack(">Q", n)
        try:
            with self.lock:
                self.sock.sendall(head + d)
        except OSError:
            raise Gone

    def text(self, o):
        self._send(1, json.dumps(o).encode())

    def data(self, b):
        self._send(2, b)

    def close(self):
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


def hello(h, key):
    """Opens the socket; the first message must carry the key."""
    h.connection.settimeout(6)
    ws = WS(h)
    try:
        m = json.loads(ws.recv())
    except ValueError:
        raise Gone
    if not isinstance(m, dict):
        raise Gone
    ok = key(str(m.get("k"))) if callable(key) else secrets.compare_digest(str(m.get("k")).encode(), key.encode())
    if not ok:
        raise Gone
    h.ws_hello = m
    h.connection.settimeout(15)
    return ws


# ---------------------------------------------------------------- video
ENCODERS = [
    ["-c:v", "h264_amf", "-usage", "ultralowlatency", "-rc", "cbr", "-profile:v", "constrained_baseline"],
    ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ull", "-rc", "cbr", "-profile:v", "baseline"],
    ["-c:v", "h264_mf", "-hw_encoding", "1", "-scenario", "display_remoting", "-rate_control", "cbr"],
    ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency", "-profile:v", "baseline"],
]


def _start(enc, height, kbit):
    size = "" if height >= 1080 else f",scale=-2:{height}:flags=fast_bilinear"
    return subprocess.Popen(
        [shutil.which("ffmpeg"), "-hide_banner", "-loglevel", "quiet", "-nostdin",
         *(["-init_hw_device", f"d3d11va=dd:{OUTPUT['adapter']}", "-filter_hw_device", "dd"] if OUTPUT.get("adapter") else []),
         "-filter_complex", f"ddagrab=output_idx={OUTPUT['idx']}:framerate=60:draw_mouse=0,hwdownload,format=bgra{size},format=nv12",
         "-fps_mode", "passthrough", *enc, "-b:v", f"{kbit}k", "-maxrate", f"{kbit}k", "-bufsize", f"{kbit // 12}k",
         "-g", "120", "-bf", "0", "-f", "mp4", "-movflags", "empty_moov+default_base_moof+frag_every_frame",
         "-flush_packets", "1", "pipe:1"],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=0, creationflags=NO_WINDOW)


def _exact(f, n):
    out = bytearray()
    while len(out) < n:
        b = f.read(n - len(out))
        if not b:
            return None
        out += b
    return bytes(out)


def _pieces(f):
    """The first piece is ftyp+moov, then one moof+mdat per picture."""
    buf = b""
    while True:
        head = _exact(f, 8)
        if not head:
            return
        n, kind = struct.unpack(">I4s", head)
        if n < 8 or n > 20_000_000:
            return
        body = _exact(f, n - 8) if n > 8 else b""
        if body is None:
            return
        buf += head + body
        if kind in (b"moov", b"mdat"):
            yield kind == b"moov", buf
            buf = b""


def _stop(proc):
    if proc:
        proc.kill()
        proc.wait()
        proc.stdout.close()


def video(h, key):
    global _viewers, _encoder
    try:
        ws = hello(h, key)
    except Gone:
        return
    with _vlock:
        full = _viewers >= MAX_VIEWERS
        _viewers += not full
    proc, cond, st = None, threading.Condition(), {"acked": 0, "gone": False}

    def reader():
        try:
            while True:
                m = ws.recv()
                if m.startswith("a"):
                    with cond:
                        st["acked"] += max(0, min(1000, int(m[1:])))
                        cond.notify()
        except (Gone, ValueError):
            pass
        with cond:
            st["gone"] = True
            cond.notify()

    try:
        if full or not shutil.which("ffmpeg"):
            ws.text({"err": "busy" if full else "no ffmpeg"})
            return
        threading.Thread(target=reader, daemon=True).start()
        level, good, up_after, short, sent = 0, time.time(), 20, 0, 0
        while not st["gone"]:
            begun, pics, again, mark = time.time(), 0, False, 0
            t0, waited, size = begun, 0.0, 0
            if st.get("gen", OUTPUT.get("gen", 0)) != OUTPUT.get("gen", 0):
                ws.text({"err": "switch"})
                return
            st["gen"] = OUTPUT.get("gen", 0)
            for enc in ([_encoder] if _encoder else ENCODERS):
                proc = _start(enc, *LEVELS[level])
                for init, piece in _pieces(proc.stdout):
                    if OUTPUT.get("gen", 0) != st["gen"]:
                        again = True
                        break
                    with cond:
                        t = time.time()
                        while sent - st["acked"] >= WINDOW and not st["gone"]:
                            if not cond.wait(8):
                                st["gone"] = True
                        waited += time.time() - t
                        if st["gone"]:
                            raise Gone
                    ws.data(piece)
                    if init:
                        ws.text({"h": LEVELS[level][0], "kbit": LEVELS[level][1]})
                        continue
                    _encoder = enc
                    pics += 1
                    sent += 1
                    size += len(piece)
                    now = time.time()
                    if now - t0 < 3:
                        continue
                    slow, rate = waited / (now - t0), size * 8 / 1000 / (now - t0)
                    STATS.update(phone=h.client_address[0], fps=round((pics - mark) / (now - t0), 1), waiting=round(slow, 2),
                                 kbit=round(rate), height=LEVELS[level][0], at=now)
                    mark = pics
                    t0, waited, size = now, 0.0, 0
                    if slow > 0.35 and (rate <= 400 or level == len(LEVELS) - 1):
                        ws.text({"err": "slow"})  # the phone goes to the light mode
                        time.sleep(1)  # let it arrive before closing
                        return
                    if slow > 0.35:
                        if now - begun < 30 and good > begun - 1:
                            up_after = min(300, up_after * 2)
                        level = next((i for i in range(level + 1, len(LEVELS)) if LEVELS[i][1] <= rate), len(LEVELS) - 1)
                        good, again = now, True
                        break
                    if slow > 0.1:
                        good = now
                    elif level and now - good > up_after:
                        level, good, again = level - 1, now, True
                        break
                _stop(proc)
                proc = None
                if pics or again:
                    break
            if again:
                continue
            # ffmpeg stopped by itself: screen locked, admin prompt, or a new resolution
            short = short + 1 if time.time() - begun < 5 else 0
            if not pics:
                _encoder = None
            if short >= 3:
                ws.text({"err": "The screen cannot be shown now (locked or an admin prompt)"})
                return
            time.sleep(0.7)
    except Gone:
        pass
    finally:
        _stop(proc)
        if not full:
            with _vlock:
                _viewers -= 1
        ws.close()


# ---------------------------------------------------------------- input and pointer
class CURSORINFO(ctypes.Structure):
    _fields_ = [("size", wt.DWORD), ("flags", wt.DWORD), ("cur", wt.HANDLE), ("pt", wt.POINT)]


_u = ctypes.WinDLL("user32")
_u.LoadCursorW.argtypes, _u.LoadCursorW.restype = [wt.HINSTANCE, ctypes.c_void_p], wt.HANDLE
_SHAPES = {}
INPUT = {"touch", "mouse", "scroll", "zoom", "click", "button", "livetype", "keyhold", "pad"}
# deck keys that also go over the open link: no new request per tap
FAST = {"keys", "media", "volume", "volstep", "mute", "mic"}


def pointer():
    """[x, y, shape] in fractions of the screen; shape 0 hidden, 1 arrow, 2 text, 3 hand."""
    if not _SHAPES:
        _SHAPES.update({_u.LoadCursorW(None, 32513): 2, _u.LoadCursorW(None, 32649): 3})
    c = CURSORINFO(size=ctypes.sizeof(CURSORINFO))
    if not _u.GetCursorInfo(ctypes.byref(c)):
        return [0, 0, 0]
    a = OUTPUT["area"] or (0, 0, _u.GetSystemMetrics(0), _u.GetSystemMetrics(1))
    x, y = (c.pt.x - a[0]) / a[2], (c.pt.y - a[1]) / a[3]
    if c.flags != 1 or not (0 <= x < 1 and 0 <= y < 1):
        return [0, 0, 0]
    return [round(x, 5), round(y, 5), _SHAPES.get(c.cur, 1)]


def control(h, key, do):
    """Touches, mouse and typing without a round trip each; sends back where the pointer is."""
    try:
        ws = hello(h, key)
    except Gone:
        return
    st, held = {"show": False, "gone": False}, set()

    def follow():
        last = None
        try:
            while not st["gone"]:
                if not st["show"]:
                    last = None
                    time.sleep(0.1)
                    continue
                p = pointer()
                if p != last:
                    ws.text({"c": p})
                    last = p
                time.sleep(0.012)
        except Gone:
            pass

    threading.Thread(target=follow, daemon=True).start()
    try:
        ws.text({"ok": 1})
        while True:
            try:
                m = json.loads(ws.recv())
                if "p" in m:
                    ws.text({"p": 1})
                elif "show" in m:
                    st["show"] = bool(m["show"])
                elif m.get("a") in INPUT or m.get("a") in FAST:
                    b = m.get("b") or {}
                    if m["a"] == "button":
                        (held.add if b.get("down") else held.discard)(b.get("button"))
                    elif m["a"] in ("keyhold", "pad") and ("key" in b or "btn" in b):
                        tag = (m["a"], b.get("key") or b.get("btn"))
                        (held.add if b.get("down") else held.discard)(tag)
                    r = do(m["a"], b)
                    if not r.get("ok"):
                        ws.text({"e": r.get("error") or "That did not work"})
            except Gone:
                raise
            except Exception as e:
                ws.text({"e": str(e)})
    except Gone:
        pass
    finally:
        st["gone"] = True
        for b in held:  # the phone vanished with a button or key held
            try:
                if isinstance(b, tuple):
                    do(b[0], {"key" if b[0] == "keyhold" else "btn": b[1], "down": False})
                else:
                    do("button", {"button": b, "down": False})
            except Exception:
                pass
        ws.close()
