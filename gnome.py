"""GNOME (Mutter) screen casts, remote input and clipboard over D-Bus, for Phone Deck on Linux.

These are the same interfaces GNOME's own Remote Desktop uses. They work on Wayland and on X11, and ask
nothing: any program in your own session may use them. While one is open, GNOME shows a sharing icon in the
top bar.
"""
import os
import select
import threading
import time

import gi
from gi.repository import Gio, GLib

RD, RD_PATH = "org.gnome.Mutter.RemoteDesktop", "/org/gnome/Mutter/RemoteDesktop"
SC, SC_PATH = "org.gnome.Mutter.ScreenCast", "/org/gnome/Mutter/ScreenCast"
RDS, SCS = RD + ".Session", SC + ".Session"

_bus, _blk = None, threading.Lock()


def bus():
    """The session bus; a GLib loop on its own thread delivers the signals."""
    global _bus
    with _blk:
        if _bus is None:
            _bus = Gio.bus_get_sync(Gio.BusType.SESSION)
            threading.Thread(target=GLib.MainLoop().run, daemon=True, name="glib").start()
    return _bus


def call(name, path, iface, method, args=None, rtype=None, timeout=5000):
    r = bus().call_sync(name, path, iface, method, args, GLib.VariantType(rtype) if rtype else None,
                        Gio.DBusCallFlags.NONE, timeout, None)
    return r.unpack() if r is not None else None


def get_prop(name, path, iface, prop):
    return call(name, path, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", (iface, prop)), "(v)")[0]


def set_prop(name, path, iface, prop, value):
    call(name, path, "org.freedesktop.DBus.Properties", "Set", GLib.Variant("(ssv)", (iface, prop, value)))


def available():
    try:
        call("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetNameOwner",
             GLib.Variant("(s)", (SC,)), "(s)")
        return True
    except Exception:
        return False


class Cast:
    """A screen cast of the main screen. remote=True also takes input and the clipboard.
    cursor: 0 hidden, 1 drawn into the picture."""

    def __init__(self, cursor=1, remote=False):
        b = bus()
        self.closed, self.node, self.subs, self.rd = threading.Event(), None, [], None
        self.clip = {"text": None, "own": False}
        opts = {}
        if remote:
            self.rd = call(RD, RD_PATH, RD, "CreateSession", None, "(o)")[0]
            opts["remote-desktop-session-id"] = GLib.Variant("s", get_prop(RD, self.rd, RDS, "SessionId"))
        self.sc = call(SC, SC_PATH, SC, "CreateSession", GLib.Variant("(a{sv})", (opts,)), "(o)")[0]
        self.stream = call(SC, self.sc, SCS, "RecordMonitor",
                           GLib.Variant("(sa{sv})", ("", {"cursor-mode": GLib.Variant("u", cursor)})), "(o)")[0]
        got = threading.Event()

        def added(_c, _s, _p, _i, _n, params, *_):
            self.node = params.unpack()[0]
            got.set()

        def closed(*_):
            self.closed.set()

        self.subs.append(b.signal_subscribe(None, SC + ".Stream", "PipeWireStreamAdded", self.stream, None, 0, added))
        self.subs.append(b.signal_subscribe(None, SCS, "Closed", self.sc, None, 0, closed))
        if remote:
            self.subs.append(b.signal_subscribe(None, RDS, "Closed", self.rd, None, 0, closed))
            self.subs.append(b.signal_subscribe(None, RDS, "SelectionOwnerChanged", self.rd, None, 0, self._owner))
            self.subs.append(b.signal_subscribe(None, RDS, "SelectionTransfer", self.rd, None, 0, self._transfer))
        try:
            if remote:
                call(RD, self.rd, RDS, "Start")
            else:
                call(SC, self.sc, SCS, "Start")
            if not got.wait(5):
                raise OSError("the screen cast did not start")
            p = get_prop(SC, self.stream, SC + ".Stream", "Parameters")
            self.pos, self.size = tuple(p.get("position", (0, 0))), tuple(p["size"])
            if remote:
                try:
                    call(RD, self.rd, RDS, "EnableClipboard", GLib.Variant("(a{sv})", ({},)))
                except Exception:
                    pass
        except Exception:
            self.stop()
            raise

    @property
    def alive(self):
        return not self.closed.is_set()

    def stop(self):
        self.closed.set()
        for s in self.subs:
            bus().signal_unsubscribe(s)
        self.subs = []
        try:
            if self.rd:
                call(RD, self.rd, RDS, "Stop", timeout=2000)
            else:
                call(SC, self.sc, SCS, "Stop", timeout=2000)
        except Exception:
            pass

    # ---------------------------------------------------------------- input
    def _rd(self, method, sig, *args):
        call(RD, self.rd, RDS, method, GLib.Variant(sig, args))

    def keycode(self, code, down):
        self._rd("NotifyKeyboardKeycode", "(ub)", code, down)

    def keysym(self, sym, down):
        self._rd("NotifyKeyboardKeysym", "(ub)", sym, down)

    def move(self, dx, dy):
        self._rd("NotifyPointerMotionRelative", "(dd)", float(dx), float(dy))

    def button(self, btn, down):
        self._rd("NotifyPointerButton", "(ib)", btn, down)

    def scroll(self, dx, dy):
        self._rd("NotifyPointerAxis", "(ddu)", float(dx), float(dy), 0)

    def scroll_steps(self, steps):
        self._rd("NotifyPointerAxisDiscrete", "(ui)", 0, int(steps))

    def touch_down(self, slot, x, y):
        self._rd("NotifyTouchDown", "(sudd)", self.stream, slot, float(x), float(y))

    def touch_move(self, slot, x, y):
        self._rd("NotifyTouchMotion", "(sudd)", self.stream, slot, float(x), float(y))

    def touch_up(self, slot):
        self._rd("NotifyTouchUp", "(u)", slot)

    # ---------------------------------------------------------------- clipboard
    MIMES = ["text/plain;charset=utf-8", "UTF8_STRING", "text/plain", "STRING", "TEXT"]

    def _owner(self, _c, _s, _p, _i, _n, params, *_):
        opts = params.unpack()[0]
        self.clip["own"] = bool(opts.get("session-is-owner"))
        m = opts.get("mime-types") or []
        if isinstance(m, tuple) and len(m) == 1 and isinstance(m[0], (list, tuple)):  # sent as (as)
            m = m[0]
        self.clip["mimes"] = [x for x in m if isinstance(x, str)]

    def _transfer(self, _c, _s, _p, _i, _n, params, *_):
        mime, serial = params.unpack()
        ok = False
        try:
            r, fds = bus().call_with_unix_fd_list_sync(RD, self.rd, RDS, "SelectionWrite", GLib.Variant("(u)", (serial,)),
                                                       GLib.VariantType("(h)"), Gio.DBusCallFlags.NONE, 3000, None, None)
            fd = fds.get(r.unpack()[0])
            with os.fdopen(fd, "wb") as f:
                f.write((self.clip["text"] or "").encode())
            ok = True
        except Exception:
            pass
        try:
            self._rd("SelectionWriteDone", "(ub)", serial, ok)
        except Exception:
            pass

    def set_clipboard(self, text):
        self.clip["text"] = text
        call(RD, self.rd, RDS, "SetSelection",
             GLib.Variant("(a{sv})", ({"mime-types": GLib.Variant("as", self.MIMES)},)))
        self.clip["own"] = True

    def get_clipboard(self):
        if self.clip["own"]:
            return self.clip["text"] or ""
        offered = self.clip.get("mimes")
        for mime in [m for m in self.MIMES if not offered or m in offered]:
            try:
                r, fds = bus().call_with_unix_fd_list_sync(RD, self.rd, RDS, "SelectionRead", GLib.Variant("(s)", (mime,)),
                                                           GLib.VariantType("(h)"), Gio.DBusCallFlags.NONE, 3000, None, None)
            except Exception:
                continue
            fd = fds.get(r.unpack()[0])
            data, end = b"", time.time() + 2
            try:
                while time.time() < end and len(data) < 4_000_000:
                    if not select.select([fd], [], [], max(0.0, end - time.time()))[0]:
                        break
                    chunk = os.read(fd, 65536)
                    if not chunk:
                        break
                    data += chunk
            finally:
                os.close(fd)
            return data.decode("utf-8", "replace")
        return ""
