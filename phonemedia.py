"""Sound and camera between the phone and the PC, over WebSockets.

/ws/sound  PC sound -> phone (what the speakers play, 48 kHz stereo, 16-bit)
/ws/mic    phone microphone -> PC (into the VB-Audio "CABLE Input" device; apps use "CABLE Output" as their mic)
/ws/cam    phone camera -> PC (JPEG pictures -> the "OBS Virtual Camera" webcam)
"""
import ctypes
import io
import json
import os
import threading
import time
import warnings

warnings.filterwarnings("ignore", message="data discontinuity")  # harmless; soundcard says it many times a minute

import live

STATE = {"sound": 0, "mic": None, "cam": None}
_ole = ctypes.OleDLL("ole32")


def _com():
    try:
        _ole.CoInitializeEx(None, 0)
    except OSError:
        pass


# While the phone plays the PC's sound, Windows sends it to VB-Cable (nobody hears that) instead of the laptop
# speakers. Muting the speakers would not work: the phone would get silence too. The old outputs come back
# when the last phone stops; the file brings them back if the server was stopped in between.
_QUIET = {"n": 0, "old": None}
_QLOCK = threading.Lock()
_QFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sound-quiet.json")


def _roles():
    from pycaw.constants import ERole
    return (ERole.eConsole, ERole.eMultimedia, ERole.eCommunications)


def _defaults():
    from pycaw.pycaw import AudioUtilities
    en = AudioUtilities.GetDeviceEnumerator()
    return [en.GetDefaultAudioEndpoint(0, r.value).GetId() for r in _roles()]


def _set_defaults(ids):
    from pycaw.pycaw import AudioUtilities
    for role, did in zip(_roles(), ids):
        AudioUtilities.SetDefaultDevice(did, [role])


def _quiet(cable):
    with _QLOCK:
        if _QUIET["n"] == 0:
            old = _defaults()
            with open(_QFILE, "w") as f:
                json.dump({"old": old, "cable": cable.id}, f)
            _set_defaults([cable.id] * 3)
            _QUIET["old"] = old
        _QUIET["n"] += 1


def _loud():
    with _QLOCK:
        _QUIET["n"] -= 1
        if _QUIET["n"] > 0 or not _QUIET["old"]:
            return
        old, _QUIET["old"] = _QUIET["old"], None
        try:
            _set_defaults(old)
        finally:
            try:
                os.remove(_QFILE)
            except OSError:
                pass


def _recover():
    try:
        with open(_QFILE) as f:
            saved = json.load(f)
    except Exception:
        return
    try:
        _com()
        if _defaults()[0] == saved["cable"]:  # still on the cable: put the speakers back
            _set_defaults(saved["old"])
        os.remove(_QFILE)
    except Exception:
        pass


threading.Thread(target=_recover, daemon=True).start()


def status():
    out = {"sound": STATE["sound"], "mic": STATE["mic"], "cam": STATE["cam"]}
    out["cable"] = False

    def look():  # own thread: the web server's threads may already use COM in another mode
        try:
            import soundcard as sc
            _com()
            out["cable"] = any("CABLE Input" in s.name for s in sc.all_speakers())
        except Exception as e:
            out["why"] = "sound: " + repr(e)[:200]
    t = threading.Thread(target=look, daemon=True)
    t.start()
    t.join(3)
    try:
        import pyvirtualcam  # noqa: F401
        out["camlib"] = True
    except Exception as e:
        out["camlib"] = False
        out["camwhy"] = repr(e)[:200]
    return out


def sound(h, check):
    """Streams what the PC plays. 20 ms pieces; the phone keeps about 80 ms in hand."""
    try:
        ws = live.hello(h, check)
    except live.Gone:
        return
    gone = {"v": False}

    def reader():
        try:
            while True:
                ws.recv()
        except Exception:
            gone["v"] = True
    threading.Thread(target=reader, daemon=True).start()
    STATE["sound"] += 1
    quiet = False
    try:
        import numpy as np
        import soundcard as sc
        _com()
        spk = sc.default_speaker()
        cable = next((s for s in sc.all_speakers() if s.name.startswith("CABLE Input")), None)
        # the phone mic also plays into the cable: then the laptop keeps playing, or calls would hear the PC
        if cable is not None and STATE["mic"] is None:
            try:
                _quiet(cable)
                quiet = True
                spk = cable
            except Exception:
                pass
        mic = sc.get_microphone(id=spk.id, include_loopback=True)
        ws.text({"rate": 48000, "ch": 2, "dev": spk.name, "quiet": quiet})
        with mic.recorder(samplerate=48000, channels=2, blocksize=480) as rec:
            last_dev = spk.name
            n = 0
            while not gone["v"]:
                d = rec.record(numframes=960)
                if d is None or not len(d):
                    continue
                ws.data((np.clip(d, -1, 1) * 32767).astype("<i2").tobytes())
                n += 1
                if quiet and n % 10 == 0 and STATE["mic"] is not None:
                    ws.text({"err": "The phone mic is on, so the laptop plays its sound again. Tap Sound again."})
                    break
                if n % 100 == 0 and sc.default_speaker().name != last_dev:
                    ws.text({"err": "The PC switched its sound output. Tap Sound again."})
                    break
    except live.Gone:
        pass
    except Exception as e:
        try:
            ws.text({"err": f"PC sound is not available: {e}"})
        except Exception:
            pass
    finally:
        if quiet:
            try:
                _loud()
            except Exception:
                pass
        STATE["sound"] -= 1
        ws.close()


def mic(h, check):
    """The phone's microphone plays into VB-Audio Cable, so PC apps hear it as a microphone."""
    try:
        ws = live.hello(h, check)
    except live.Gone:
        return
    try:
        import numpy as np
        import soundcard as sc
        _com()
        cable = next((s for s in sc.all_speakers() if "CABLE Input" in s.name), None)
        if cable is None:
            ws.text({"err": "Install VB-Audio Cable on the PC first (Tools > Phone as mic and camera)."})
            return
        ws.text({"ok": 1, "dev": "CABLE Output"})
        STATE["mic"] = time.time()
        with cable.player(samplerate=48000, channels=1, blocksize=480) as p:
            while True:
                b = ws.recv_bytes()
                if not b:
                    continue
                p.play(np.frombuffer(b, "<i2").astype("float32") / 32768)
                STATE["mic"] = time.time()
    except (live.Gone, ValueError):
        pass
    except Exception as e:
        try:
            ws.text({"err": str(e)})
        except Exception:
            pass
    finally:
        STATE["mic"] = None
        ws.close()


def cam(h, check):
    """JPEG pictures from the phone camera become a webcam on the PC."""
    try:
        ws = live.hello(h, check)
    except live.Gone:
        return
    camera = None
    try:
        import numpy as np
        import pyvirtualcam
        from PIL import Image
        ws.text({"ok": 1})
        STATE["cam"] = time.time()
        size = None
        while True:
            b = ws.recv_bytes()
            if not b:
                continue
            img = Image.open(io.BytesIO(b)).convert("RGB")
            if img.size != size:
                if camera:
                    camera.close()
                size = img.size
                try:  # the OBS Virtual Camera (signed driver, comes with OBS Studio); any other one as a fallback
                    camera = pyvirtualcam.Camera(size[0], size[1], 30, backend="obs", fmt=pyvirtualcam.PixelFormat.RGB)
                except Exception:
                    camera = pyvirtualcam.Camera(size[0], size[1], 30, fmt=pyvirtualcam.PixelFormat.RGB)
                ws.text({"cam": camera.device})
            camera.send(np.asarray(img))
            STATE["cam"] = time.time()
    except (live.Gone, ValueError):
        pass
    except Exception as e:
        try:
            ws.text({"err": f"The webcam is not ready on the PC: {e}"})
        except Exception:
            pass
    finally:
        if camera:
            camera.close()
        STATE["cam"] = None
        ws.close()
