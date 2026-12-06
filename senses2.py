"""Phone Deck senses, part 2: the PC side.
- Point to click: a camera frame from the phone is found on the PC screen; the mouse goes to the spot the phone points at.
- Magnifier: a zoomed live picture around the mouse, for the phone's screen; a tap there clicks that spot.
- Bias light: the colours along the edge of a PC screen, for the phone's screen behind the monitor.
- Fell-asleep pause / pick-up mute / flip-to-focus: pause, mute, quiet the notifications, and put it all back.
- Hotspot walk-away: when the PC uses the phone's hotspot, a weak signal means the phone (you) went away.
senses.do() passes the actions it does not know to do() here."""
import base64
import ctypes
import ctypes.wintypes as wt
import io
import subprocess
import threading
import time
import winreg

S = F = None
NO_WINDOW = 0x08000000
u32 = ctypes.windll.user32


def init(server, feats):
    global S, F
    S, F = server, feats
    threading.Thread(target=_sig_loop, daemon=True, name="hotspot-walk").start()
    threading.Thread(target=_focus_loop, daemon=True, name="focus-end").start()


def _log(m):
    print(time.strftime("%H:%M:%S") + "  " + m, flush=True)


def _playing():
    try:
        return bool((S.media_info() or {}).get("playing"))
    except Exception:
        return False


def _mute(v):
    """set the speaker mute; returns what it was"""
    def go():
        ev = S.speaker_ev()
        was = bool(ev.GetMute())
        ev.SetMute(1 if v else 0, None)
        return was
    return S.on_com(go)


def _virt():
    """the virtual desktop's top-left corner (screens left of the main one have negative x)"""
    return u32.GetSystemMetrics(76), u32.GetSystemMetrics(77)


def _monitors():
    """every screen as (left, top, right, bottom) in desktop coordinates, left to right"""
    out = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wt.RECT), ctypes.c_double)
    def cb(h, dc, r, d):
        out.append((r.contents.left, r.contents.top, r.contents.right, r.contents.bottom))
        return 1
    u32.EnumDisplayMonitors(0, 0, proc(cb), 0)
    return sorted(out)


def _grab(box=None):
    """a screenshot of box (desktop coordinates), or of every screen"""
    from PIL import ImageGrab
    if box is None:
        return ImageGrab.grab(all_screens=True)
    vx, vy = _virt()
    full = ImageGrab.grab(all_screens=True)
    return full.crop((box[0] - vx, box[1] - vy, box[2] - vx, box[3] - vy))


def _cursor():
    p = wt.POINT()
    u32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def _jpeg(img, q=70):
    b = io.BytesIO()
    img.save(b, "JPEG", quality=q)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def _click(button="left"):
    down, up = (S.M_RDOWN, S.M_RUP) if button == "right" else (S.M_LDOWN, S.M_LUP)
    S.mouse(flags=down)
    S.mouse(flags=up)


# ---------------------------------------------------------------- point to click
_POINT = {"w": 0, "at": 0}


def point(body):
    """the phone's back camera sees part of the PC screen: move the mouse to what the middle of the picture shows"""
    from PIL import Image
    import numpy as np
    import senses
    t0 = time.time()
    if body.get("click"):
        _click(body.get("button", "left"))
        return {"ok": True}
    data = body.get("img") or ""
    photo = Image.open(io.BytesIO(base64.b64decode(data[data.find(",") + 1:]))).convert("RGB")
    e = senses._edges(photo, 160)
    if (e > 6).mean() < 0.004:
        return {"ok": False, "why": "plain"}
    work = 640
    shot = _grab()
    full = senses._edges(shot, work)
    H, W = full.shape
    ar = photo.height / photo.width
    tpl = {}

    def search(scales, box=None):
        """try each width in scales, only inside box (x0, y0, x1, y1) of the screen if given"""
        x0, y0, x1, y1 = box or (0, 0, W, H)
        scr = full[y0:y1, x0:x1]
        h, w = scr.shape
        ii = np.zeros((h + 1, w + 1)); ii[1:, 1:] = scr.cumsum(0).cumsum(1)
        ii2 = np.zeros((h + 1, w + 1)); ii2[1:, 1:] = (scr.astype(np.float64) ** 2).cumsum(0).cumsum(1)
        best = (-1, 0, 0, 0)
        for tw in scales:
            tw = int(tw); th = round(tw * ar)
            if tw < 24 or th < 16 or tw > w or th > h:
                continue
            if tw not in tpl:
                tpl[tw] = senses._edges(photo, tw)
            s, x, y = senses._ncc(scr, ii, ii2, tpl[tw])
            if s > best[0]:
                best = (s, x + x0, y + y0, tw)
        return best

    best = (-1, 0, 0, 0)
    # the phone moved only a little since the last picture: look near the last spot and size (fast)
    if _POINT["w"] and time.time() - _POINT["at"] < 3:
        lw, (lx, ly) = _POINT["w"], _POINT["xy"]
        lh = lw * ar
        box = (max(0, int(lx - lw * 0.7)), max(0, int(ly - lh * 0.7)), min(W, int(lx + lw * 1.7)), min(H, int(ly + lh * 1.7)))
        best = search([lw * f for f in (0.9, 0.95, 1.0, 1.05, 1.1)], box)
    if best[0] < 0.45:  # first picture, or lost: the whole screen, every size
        best = search(W * np.geomspace(0.12, 1.0, 18))
        best = max(best, search([best[3] * f for f in (0.92, 0.96, 1.04, 1.08)]))
    s, x, y, tw = best
    if s < 0.4:
        _POINT["w"] = 0
        return {"ok": False, "why": "lost", "score": round(s, 2), "ms": int((time.time() - t0) * 1000)}
    _POINT.update(w=tw, xy=(x, y), at=time.time())
    k = shot.width / W
    cx = (x + tw * float(body.get("fx", 0.5))) * k
    cy = (y + tw * ar * float(body.get("fy", 0.5))) * k
    vx, vy = _virt()
    u32.SetCursorPos(int(cx + vx), int(cy + vy))
    return {"ok": True, "x": int(cx + vx), "y": int(cy + vy), "score": round(s, 2), "ms": int((time.time() - t0) * 1000)}


# ---------------------------------------------------------------- magnifier
_MAG = {"box": None}


def magnify(body):
    from PIL import Image, ImageDraw
    if "fx" in body:  # a tap on the zoomed picture: click there
        b = _MAG["box"]
        if not b:
            return {"ok": False}
        x = b[0] + (b[2] - b[0]) * float(body["fx"]); y = b[1] + (b[3] - b[1]) * float(body["fy"])
        u32.SetCursorPos(int(x), int(y))
        _click(body.get("button", "left"))
        return {"ok": True}
    z = max(1.5, min(8.0, float(body.get("zoom", 3))))
    w, h = max(80, min(1600, int(body.get("w", 800)))), max(80, min(1600, int(body.get("h", 400))))
    cw, ch = int(w / z), int(h / z)
    mx, my = _cursor()
    mon = next((m for m in _monitors() if m[0] <= mx < m[2] and m[1] <= my < m[3]), _monitors()[0])
    l = max(mon[0], min(mon[2] - cw, mx - cw // 2)); t = max(mon[1], min(mon[3] - ch, my - ch // 2))
    box = (l, t, l + cw, t + ch)
    _MAG["box"] = box
    img = _grab(box).resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(img)  # where the mouse is
    px, py = (mx - l) * z, (my - t) * z
    d.ellipse((px - 7, py - 7, px + 7, py + 7), outline=(255, 60, 60), width=3)
    return {"ok": True, "img": _jpeg(img, 75)}


# ---------------------------------------------------------------- bias light
def edges(body):
    """the colours along one edge of a screen, n pieces, as #rrggbb"""
    from PIL import Image
    import numpy as np
    mons = _monitors()
    m = mons[max(0, min(len(mons) - 1, int(body.get("mon", len(mons) - 1))))]
    img = _grab(m).resize((160, 90), Image.BILINEAR)
    a = np.asarray(img, dtype=np.float32)
    n = max(1, min(12, int(body.get("n", 5))))
    side = body.get("side", "top")
    band = {"top": a[:14], "bottom": a[-14:], "left": a[:, :20].transpose(1, 0, 2), "right": a[:, -20:].transpose(1, 0, 2)}.get(side, a[:14])
    out = []
    for piece in np.array_split(band, n, axis=1):
        c = piece.reshape(-1, 3)
        # bright, colourful pixels count more (dark bars and grey text would wash it out)
        wgt = c.max(1) - c.min(1) + c.mean(1) * 0.3 + 1
        r, g, b = (c * wgt[:, None]).sum(0) / wgt.sum()
        out.append("#%02x%02x%02x" % (int(r), int(g), int(b)))
    return {"ok": True, "colors": out, "screens": len(mons)}


# ---------------------------------------------------------------- fell-asleep pause
def sleep_check():
    import smart
    return {"ok": True, "idle": int(smart.idle_secs()), "playing": _playing()}


def sleep_go(body):
    import smart
    if smart.idle_secs() < 20:  # someone is using the PC: not asleep
        return {"ok": True, "skipped": "busy"}
    paused = _playing() and S.media_cmd("play")
    if body.get("screens"):
        time.sleep(0.5)
        u32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)  # screens off
    _log(f"fell asleep: paused {bool(paused)}, screens off {bool(body.get('screens'))}")
    return {"ok": True, "paused": bool(paused)}


# ---------------------------------------------------------------- pick-up mute
_PICK = {"muted": False, "paused": False}


def pickup(body):
    if body.get("up"):
        if _PICK["muted"] or _PICK["paused"]:
            return {"ok": True}
        try:
            _PICK["muted"] = not _mute(True)
        except Exception:
            _PICK["muted"] = False
        if body.get("pause") and _playing():
            _PICK["paused"] = bool(S.media_cmd("play"))
        _log(f"pick-up: muted {_PICK['muted']}, paused {_PICK['paused']}")
        return {"ok": True, **_PICK}
    if _PICK["muted"]:
        try:
            _mute(False)
        except Exception:
            pass
    if _PICK["paused"] and not _playing():
        S.media_cmd("play")
    _log("pick-up: put down, sound back")
    _PICK.update(muted=False, paused=False)
    return {"ok": True}


# ---------------------------------------------------------------- flip-to-focus: PC notifications quiet for a while
_NOTIF = (r"Software\Microsoft\Windows\CurrentVersion\Notifications\Settings", "NOC_GLOBAL_SETTING_TOASTS_ENABLED")
_FOCUS = {"on": False, "until": 0, "was": None}


def _toasts(v):
    """turn Windows pop-up notifications on/off; returns the old value (None = not set before)"""
    k = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, _NOTIF[0], 0, winreg.KEY_READ | winreg.KEY_SET_VALUE)
    try:
        try:
            was = winreg.QueryValueEx(k, _NOTIF[1])[0]
        except FileNotFoundError:
            was = None
        if v is None:
            try:
                winreg.DeleteValue(k, _NOTIF[1])
            except FileNotFoundError:
                pass
        else:
            winreg.SetValueEx(k, _NOTIF[1], 0, winreg.REG_DWORD, int(v))
        return was
    finally:
        winreg.CloseKey(k)


def focus(body):
    if body.get("on"):
        mins = max(1, min(240, int(body.get("mins", 25))))
        if not _FOCUS["on"]:
            _FOCUS["was"] = _toasts(0)
        _FOCUS.update(on=True, until=time.time() + mins * 60)
        _log(f"focus: on for {mins} min, notifications quiet")
        return {"ok": True, "until": _FOCUS["until"]}
    return _focus_end(body.get("done"))


def _focus_end(done=False):
    if _FOCUS["on"]:
        _toasts(_FOCUS["was"])
        _FOCUS.update(on=False, until=0)
        _log("focus: " + ("done" if done else "stopped") + ", notifications back")
        if done:
            F.toast("Focus done", "Time for a short break.")
    return {"ok": True}


def _focus_loop():
    while True:  # ends the focus on time even if the phone is gone
        time.sleep(5)
        try:
            if _FOCUS["on"] and time.time() > _FOCUS["until"] + 30:
                _focus_end(True)
        except Exception as e:
            _log("focus: " + str(e))


# ---------------------------------------------------------------- hotspot walk-away: the PC's Wi-Fi signal from the phone
_SIG = {"pct": None, "ssid": "", "low_since": 0, "locked": False}


def _wifi():
    try:
        out = subprocess.run(["netsh", "wlan", "show", "interfaces"], capture_output=True, text=True, timeout=4, creationflags=NO_WINDOW).stdout
    except Exception:
        return None, ""
    pct, ssid, state = None, "", ""
    for line in out.splitlines():
        k, _, v = line.partition(":")
        k, v = k.strip().lower(), v.strip()
        if k == "signal":
            pct = int(v.rstrip("%") or 0)
        elif k == "ssid":
            ssid = v
        elif k == "state":
            state = v.lower()
    if state and state != "connected":
        return 0, ""
    return pct, ssid


def _sig_cfg():
    import smart
    return smart._cfg().get("sigwalk") or {}


def _sig_loop():
    import smart
    while True:
        time.sleep(2)
        try:
            c = _sig_cfg()
            if not c.get("on"):
                _SIG.update(low_since=0)
                continue
            pct, ssid = _wifi()
            _SIG.update(pct=pct, ssid=ssid)
            if pct is None:
                continue
            thr = int(c.get("thr", 35))
            if ssid and c.get("ssid") and ssid != c["ssid"]:
                continue  # on another network: the signal says nothing about the phone
            if pct < thr:
                _SIG["low_since"] = _SIG["low_since"] or time.time()
                if not _SIG["locked"] and time.time() - _SIG["low_since"] >= 6 and smart.idle_secs() >= 8:
                    _SIG["locked"] = True
                    u32.LockWorkStation()
                    _log(f"hotspot walk-away: signal {pct}%, the PC is locked")
            else:
                _SIG["low_since"] = 0
                if _SIG["locked"] and pct >= thr + 10:
                    _SIG["locked"] = False
                    S.mouse(1, 0); S.mouse(-1, 0)  # wake the screen, ready for the PIN / face
                    _log(f"hotspot walk-away: back ({pct}%), screen on")
        except Exception as e:
            _log("hotspot walk-away: " + str(e))
            time.sleep(10)


def sigwalk(body):
    import smart
    if "on" in body:
        with S.CFG_LOCK:
            pct, ssid = _wifi()
            smart._cfg()["sigwalk"] = {"on": bool(body["on"]), "thr": max(5, min(90, int(body.get("thr", 35)))), "ssid": ssid}
            F._save()
    pct, ssid = _wifi()
    return {"ok": True, "pct": pct, "ssid": ssid, **_sig_cfg()}


def do(a, body, dev):
    if a == "point":
        return point(body)
    if a == "magnify":
        return magnify(body)
    if a == "edges":
        return edges(body)
    if a == "sleep_check":
        return sleep_check()
    if a == "sleep_go":
        return sleep_go(body)
    if a == "pickup":
        return pickup(body)
    if a == "focus_mode":
        return focus(body)
    if a == "sigwalk":
        return sigwalk(body)
    if a == "nudge":
        F.toast(str(body.get("title", "Phone Deck"))[:60], str(body.get("text", ""))[:200])
        return {"ok": True}
    return None
