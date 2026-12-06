"""Phone Deck senses: the PC side of the features where the phone's sensors react to you and the room.
- Look-away pause: the phone's front camera lost your face, so pause what plays; play again when you look back.
- Someone's talking: the phone hears a voice near you, so the PC volume goes down until they stop.
- Doorbell ears: the phone heard a doorbell, a knock on the door or a ringing phone: pause and show it on the PC.
- Panic shake: hide every window, mute, pause the music; one tap on the phone brings it all back.
- Photo of the screen: find the photographed part on the PC screen and put a sharp screenshot of it in the clipboard.
- Live subtitles: what the PC plays, as text on the phone (read from Windows Live Captions; all on this PC).
Wave control and flick to send need nothing new here (they use media keys and the clipboard).
smart.do() passes the actions it does not know to do() here."""
import json
import subprocess
import threading
import time
from pathlib import Path

S = F = None  # server and features modules, set by smart.init
NO_WINDOW = 0x08000000


def init(server, feats):
    global S, F
    S, F = server, feats
    import senses2
    senses2.init(server, feats)


def _log(m):
    print(time.strftime("%H:%M:%S") + "  " + m, flush=True)


def _playing():
    try:
        return bool((S.media_info() or {}).get("playing"))
    except Exception:
        return False


# ---------------------------------------------------------------- look-away pause
_LOOK = {"paused": False}


def lookaway(away):
    if away:
        if _playing() and S.media_cmd("play"):
            _LOOK["paused"] = True
            _log("look-away: you looked away, paused")
            return {"ok": True, "paused": True}
        return {"ok": True, "paused": False}
    if _LOOK["paused"]:
        _LOOK["paused"] = False
        if not _playing():
            S.media_cmd("play")
        _log("look-away: you are back, playing")
        return {"ok": True, "resumed": True}
    return {"ok": True}


# ---------------------------------------------------------------- someone's talking: turn the PC down while they speak
_DUCK = {"on": False, "was": None, "set": None, "seen": 0}
_DUCK_LOCK = threading.Lock()


def _vol(v=None):
    def go():
        ev = S.speaker_ev()
        if v is not None:
            ev.SetMasterVolumeLevelScalar(max(0.0, min(1.0, v)), None)
        return ev.GetMasterVolumeLevelScalar()
    return S.on_com(go)


def _unduck():
    with _DUCK_LOCK:
        if not _DUCK["on"]:
            return
        _DUCK["on"] = False
        try:
            if _DUCK["set"] is not None and abs(_vol() - _DUCK["set"]) < 0.02:  # you did not change it yourself meanwhile
                _vol(_DUCK["was"])
        except Exception:
            pass
        _log("someone's talking: quiet again, volume back")


def _duck_watch():
    while _DUCK["on"]:
        time.sleep(0.5)
        if time.time() - _DUCK["seen"] > 3:  # the phone stopped saying "talking" (or is gone)
            _unduck()


def duck(on, level):
    if not on:
        _unduck()
        return {"ok": True, "ducked": False}
    level = max(0.05, min(0.8, float(level or 0.3)))
    with _DUCK_LOCK:
        _DUCK["seen"] = time.time()
        if _DUCK["on"]:
            return {"ok": True, "ducked": True}
        try:
            was = _vol()
            _DUCK.update(on=True, was=was, set=_vol(was * level))
        except Exception as e:
            return {"ok": False, "error": "could not set the volume: " + str(e)}
    threading.Thread(target=_duck_watch, daemon=True, name="duck").start()
    _log(f"someone's talking: volume {round(_DUCK['was'] * 100)} -> {round(_DUCK['set'] * 100)} %")
    return {"ok": True, "ducked": True}


# ---------------------------------------------------------------- doorbell ears
_DOOR = {"at": 0}
DOOR_NAMES = {"bell": "Doorbell or phone ringing", "knock": "Knocking on the door"}


def door(kind, pause):
    if time.time() - _DOOR["at"] < 8:
        return {"ok": True, "skipped": True}
    _DOOR["at"] = time.time()
    what = DOOR_NAMES.get(kind, "A sound in the room")
    paused = bool(pause) and _playing() and S.media_cmd("play")
    try:
        F.toast("Door!", what + (" · paused" if paused else "") + " · heard by your phone")
    except Exception:
        pass
    _log(f"doorbell ears: {what}, paused {bool(paused)}")
    return {"ok": True, "paused": bool(paused)}


# ---------------------------------------------------------------- panic shake
_PANIC = {"muted": False, "paused": False, "at": 0}


def panic(undo):
    def mute(v):
        def go():
            ev = S.speaker_ev()
            was = ev.GetMute()
            ev.SetMute(1 if v else 0, None)
            return was
        return S.on_com(go)

    if undo:
        S.press_combo("win+shift+m")  # the hidden windows come back
        try:
            if _PANIC["muted"]:
                mute(False)
        except Exception:
            pass
        if _PANIC["paused"] and not _playing():
            S.media_cmd("play")
        _PANIC.update(muted=False, paused=False)
        _log("panic shake: undone")
        return {"ok": True}
    if time.time() - _PANIC["at"] < 3:
        return {"ok": True, "skipped": True}
    _PANIC["at"] = time.time()
    S.press_combo("win+m")
    try:  # a second panic before Undo keeps what the first one changed
        _PANIC["muted"] = (not mute(True)) or _PANIC["muted"]
    except Exception:
        pass
    _PANIC["paused"] = bool(_playing() and S.media_cmd("play")) or _PANIC["paused"]
    _log(f"panic shake: windows hidden, sound muted {_PANIC['muted']}, music paused {_PANIC['paused']}")
    return {"ok": True, **{k: _PANIC[k] for k in ("muted", "paused")}}


# ---------------------------------------------------------------- photo of the screen -> a real screenshot of that part
def _edges(img, w):
    """grey, shrunk to width w, softened, then the strength of its edges (light and colour differences between a photo and the screen do not matter much)"""
    import numpy as np
    from PIL import Image, ImageFilter
    h = max(8, round(img.height * w / img.width))
    g = img.convert("L").resize((w, h), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.8))
    a = np.asarray(g, dtype=np.float32)
    gx = np.zeros_like(a); gy = np.zeros_like(a)
    gx[:, 1:-1] = a[:, 2:] - a[:, :-2]
    gy[1:-1, :] = a[2:, :] - a[:-2, :]
    return np.sqrt(gx * gx + gy * gy)


def _ncc(scr, ii, ii2, t):
    """best normalised match of t anywhere in scr (by FFT); ii, ii2 = summed tables of scr and scr²"""
    import numpy as np
    H, W = scr.shape
    h, w = t.shape
    n = h * w
    tz = t - t.mean()
    tn = np.sqrt((tz * tz).sum())
    if tn < 1e-3:
        return -1, 0, 0
    sh = (H + h, W + w)
    c = np.fft.irfft2(np.fft.rfft2(scr, sh) * np.conj(np.fft.rfft2(tz, sh)), sh)[:H - h + 1, :W - w + 1]
    s1 = ii[h:, w:] - ii[:-h, w:] - ii[h:, :-w] + ii[:-h, :-w]
    s2 = ii2[h:, w:] - ii2[:-h, w:] - ii2[h:, :-w] + ii2[:-h, :-w]
    sd = np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-6))
    r = c / (sd * tn)
    r[sd < 1e-2 * np.sqrt(n)] = -1  # plain areas match anything
    k = int(np.argmax(r))
    y, x = divmod(k, r.shape[1])
    return float(r[y, x]), x, y


def find_in_screen(photo, shot, work=720):
    """where on the screenshot the photo shows: (score, box in screenshot pixels)"""
    import numpy as np
    scr = _edges(shot, work)
    H, W = scr.shape
    ii = np.zeros((H + 1, W + 1)); ii[1:, 1:] = scr.cumsum(0).cumsum(1)
    ii2 = np.zeros((H + 1, W + 1)); ii2[1:, 1:] = (scr.astype(np.float64) ** 2).cumsum(0).cumsum(1)
    ar = photo.height / photo.width
    best = (-1, 0, 0, 0)

    def at(tw):
        tw = int(tw)
        th = round(tw * ar)
        if tw < 24 or th < 16 or tw > W or th > H:
            return (-1, 0, 0, tw)
        s, x, y = _ncc(scr, ii, ii2, _edges(photo, tw))
        return (s, x, y, tw)

    for f in np.geomspace(0.1, 1.0, 26):  # how much of the screen width the photo covers
        r = at(W * f)
        if r[0] > best[0]:
            best = r
    for f in np.linspace(0.92, 1.08, 9):  # finer around the best
        r = at(best[3] * f)
        if r[0] > best[0]:
            best = r
    s, x, y, tw = best
    k = shot.width / W
    th = round(tw * ar)
    return s, (round(x * k), round(y * k), round((x + tw) * k), round((y + th) * k))


def screenshot_of(body):
    from PIL import Image, ImageGrab, ImageOps
    name = S.safe_name(body.get("name") or "")
    path = (S.UPLOADS / name).resolve()
    if path.parent != S.UPLOADS.resolve() or not path.is_file():
        return {"ok": False, "error": "photo not found on the PC"}
    t0 = time.time()
    shot = ImageGrab.grab(all_screens=True)
    photo = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
    try:
        path.unlink()  # only needed for finding the spot
    except OSError:
        pass
    e = _edges(photo, 320)
    m = max(2, round(e.shape[0] * 0.08)), max(2, round(e.shape[1] * 0.08))  # leave out the edges of the photo (the screen frame)
    if (e[m[0]:-m[0], m[1]:-m[1]] > 6).mean() < 0.004:
        _log("photo of the screen: the photo is too plain to find")
        return {"ok": False, "error": "That part of the screen is too plain (one colour) to find. Include some text or icons in the photo"}
    score, box = find_in_screen(photo, shot)
    _log(f"photo of the screen: match {score:.2f} at {box}, {time.time() - t0:.1f} s")
    if score < 0.4:  # real matches score about 0.55 to 0.85, an unrelated picture about 0.3
        return {"ok": False, "error": "Could not find that part on the PC screen. Hold the phone straight at the screen and try again"}
    pad = 6
    box = (max(0, box[0] - pad), max(0, box[1] - pad), min(shot.width, box[2] + pad), min(shot.height, box[3] + pad))
    crop = shot.crop(box)
    d = time.localtime()
    out = S.UPLOADS / time.strftime("Screenshot %Y-%m-%d %H-%M-%S.png", d)
    crop.save(out)
    import smart
    smart._clip_image(out)
    if body.get("paste"):
        time.sleep(0.1)
        S.press_combo("ctrl+v")
    return {"ok": True, "size": list(crop.size), "file": out.name, "score": round(score, 2)}


# ---------------------------------------------------------------- live subtitles: read Windows Live Captions
_SUBS = {"proc": None, "text": "", "state": "off", "n": 0, "asked": 0, "started_lc": False}
_SUBS_PS = r"""
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$A = [System.Windows.Automation.AutomationElement]
$p = Get-Process LiveCaptions -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $p) { Start-Process "$env:WINDIR\System32\LiveCaptions.exe"; '{"s":"started"}'; [Console]::Out.Flush(); Start-Sleep 3 }
$last = $null; $w = $null; $box = $null
while ($true) {
  try {
    if (-not $w) {
      $p = Get-Process LiveCaptions -ErrorAction SilentlyContinue | Select-Object -First 1
      if ($p) { $w = $A::RootElement.FindFirst([System.Windows.Automation.TreeScope]::Children, (New-Object System.Windows.Automation.PropertyCondition($A::ProcessIdProperty, $p.Id))) }
    }
    if ($w -and -not $box) { $box = $w.FindFirst([System.Windows.Automation.TreeScope]::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::AutomationIdProperty, 'CaptionsTextBlock'))) }
    if ($box) { $o = @{ s = 'ok'; t = $box.Current.Name } }
    elseif ($w -and $w.FindFirst([System.Windows.Automation.TreeScope]::Descendants, (New-Object System.Windows.Automation.PropertyCondition($A::AutomationIdProperty, 'PrivacyInfoTitleTextBlock')))) { $o = @{ s = 'setup' } }
    elseif ($w) { $o = @{ s = 'wait' } } else { $o = @{ s = 'none' } }
  } catch { $w = $null; $box = $null; $o = @{ s = 'wait' } }
  $j = $o | ConvertTo-Json -Compress
  if ($j -ne $last) { $j; [Console]::Out.Flush(); $last = $j }
  Start-Sleep -Milliseconds 300
}
"""


def _subs_read(p):
    for line in p.stdout:
        try:
            o = json.loads(line.decode("utf-8", "replace").strip() or "{}")
        except ValueError:
            continue
        if o.get("s") == "started":
            _SUBS["started_lc"] = True
            continue
        _SUBS["state"] = o.get("s", "wait")
        if "t" in o and o["t"] != _SUBS["text"]:
            _SUBS["text"] = o["t"] or ""
            _SUBS["n"] += 1
    if _SUBS["proc"] is p:
        _SUBS.update(proc=None, state="off")


def _subs_stop():
    p = _SUBS["proc"]
    _SUBS.update(proc=None, state="off", text="")
    if p:
        try:
            p.kill()
        except Exception:
            pass
    if _SUBS["started_lc"]:  # we opened Live Captions, so we close it again
        _SUBS["started_lc"] = False
        subprocess.run(["taskkill", "/IM", "LiveCaptions.exe", "/F"], capture_output=True, creationflags=NO_WINDOW)
    _log("live subtitles: off")


def _subs_idle():
    while _SUBS["proc"]:
        time.sleep(2)
        if time.time() - _SUBS["asked"] > 20:  # the phone stopped asking: it closed or went away
            _subs_stop()


def subs(body):
    if body.get("off"):
        _subs_stop()
        return {"ok": True, "state": "off"}
    _SUBS["asked"] = time.time()
    if not _SUBS["proc"]:
        p = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", _SUBS_PS],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
        _SUBS.update(proc=p, state="wait", text="", n=0)
        threading.Thread(target=_subs_read, args=(p,), daemon=True, name="subs").start()
        threading.Thread(target=_subs_idle, daemon=True, name="subs-idle").start()
        _log("live subtitles: on")
    return {"ok": True, "state": _SUBS["state"], "text": _SUBS["text"][-600:], "n": _SUBS["n"]}


def do(a, body, dev):
    if a == "lookaway":
        return lookaway(bool(body.get("away")))
    if a == "duck":
        return duck(bool(body.get("on")), body.get("level"))
    if a == "door":
        return door(body.get("kind"), body.get("pause", True))
    if a == "panic":
        return panic(bool(body.get("undo")))
    if a == "screenshot_of":
        return screenshot_of(body)
    if a == "subs":
        return subs(body)
    if a == "sense_log":
        _log("phone: " + str(body.get("m", ""))[:300])
        return {"ok": True}
    import senses2
    return senses2.do(a, body, dev)
