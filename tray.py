"""Phone Deck in the system tray: no black window. Right-click the icon for the QR code, phones and settings.

Started by start-deck.bat (pythonw server.py --tray). The server itself runs as a child process, as before.
"""
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
LOG = HERE / "deck.log"
STARTUP = Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "Phone Deck.lnk"


def icon_image(off=False):
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cols = ["#5b8cff", "#a78bfa", "#34d399", "#5b8cff"] if not off else ["#666"] * 4
    for i, c in enumerate(cols):
        x, y = (i % 2) * 33, (i // 2) * 33
        d.rounded_rectangle([x + 2, y + 2, x + 29, y + 29], 7, fill=c)
    return img


def _cfg():
    try:
        return json.loads((HERE / "config.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


def api(path, body=None):
    c = _cfg()
    req = urllib.request.Request(f"http://127.0.0.1:{c.get('port', 8765)}{path}",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Key": c.get("key", ""), "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())


# ---------------------------------------------------------------- QR window
_QR = {"p": None}


def show_qr():
    # Its own small program: Tk on a side thread crashed the whole tray (and the server with it).
    p = _QR["p"]
    if p is not None and p.poll() is None:
        return  # already open
    _QR["p"] = subprocess.Popen([sys.executable, str(HERE / "tray.py"), "--qr"], cwd=str(HERE))


def _qr_window():
    import tkinter as tk
    import qrcode
    from PIL import ImageTk
    sys.path.insert(0, str(HERE))
    import server  # only for lan_ips(); importing does not start anything
    c = _cfg()
    root = tk.Tk()
    root.title("Phone Deck")
    root.configure(bg="#10121a")
    root.attributes("-topmost", True)
    imgs = []

    def draw():
        for w in root.winfo_children():
            w.destroy()
        c2 = _cfg()
        tk.Label(root, text="Scan with the phone camera, or open the Phone Deck app", fg="#eef0f6", bg="#10121a",
                 font=("Segoe UI", 12, "bold")).pack(padx=20, pady=(16, 8))
        ips = server.lan_ips() or [("127.0.0.1", "this PC")]
        row = tk.Frame(root, bg="#10121a")
        row.pack(padx=12)
        for ip, name in ips[:3]:
            url = f"http://{ip}:{c2.get('port', 8765)}/?k={c2.get('key', '')}"
            q = qrcode.QRCode(border=2, box_size=6)
            q.add_data(url)
            im = ImageTk.PhotoImage(q.make_image(fill_color="black", back_color="white").get_image())
            imgs.append(im)
            f = tk.Frame(row, bg="#10121a")
            f.pack(side="left", padx=8, pady=4)
            tk.Label(f, image=im, bg="#10121a").pack()
            tk.Label(f, text=f"{name}\n{ip}", fg="#9aa0b4", bg="#10121a", font=("Segoe UI", 9)).pack()
        b = tk.Frame(root, bg="#10121a")
        b.pack(pady=12)

        def new_key():
            from tkinter import messagebox
            if messagebox.askyesno("New QR code", "Browsers that used the old QR code are logged out. "
                                   "Phones paired with the app stay connected. Continue?", parent=root):
                try:
                    api("/api/do/new_main_key", {})
                except Exception as e:
                    messagebox.showerror("Phone Deck", f"The server did not answer: {e}", parent=root)
                draw()
        tk.Button(b, text="New QR code", command=new_key).pack(side="left", padx=6)
        tk.Button(b, text="Close", command=root.destroy).pack(side="left", padx=6)
    draw()
    root.mainloop()


# ---------------------------------------------------------------- start with Windows
def startup_on():
    return STARTUP.exists()


def toggle_startup(icon, item):
    if STARTUP.exists():
        STARTUP.unlink()
    else:
        pyw = Path(sys.executable).with_name("pythonw.exe")
        ps = ("$s = (New-Object -ComObject WScript.Shell).CreateShortcut($env:PD_LNK); $s.TargetPath = $env:PD_EXE; "
              "$s.Arguments = '\"' + $env:PD_SRV + '\" --tray'; $s.WorkingDirectory = $env:PD_DIR; $s.Save()")
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000,
                       env={**os.environ, "PD_LNK": str(STARTUP), "PD_EXE": str(pyw), "PD_SRV": str(HERE / "server.py"),
                            "PD_DIR": str(HERE)})


# ---------------------------------------------------------------- phones menu
def _phones():
    try:
        return [d for d in api("/api/extras")["devices"] if not d.get("owner")], None
    except Exception as e:
        return [], str(e)


def phones_menu():
    try:  # a broken menu must never take the server down with it
        items = list(_phones_items())
    except Exception as e:
        print("phones menu:", repr(e))
        items = [pystray.MenuItem("Phones could not be listed", None, enabled=False)]
    yield from items


def _phones_items():
    lst, err = _phones()
    if err:
        yield pystray.MenuItem("The server is starting…", None, enabled=False)
        return
    if not lst:
        yield pystray.MenuItem("No phone paired yet", None, enabled=False)
    for d in lst:
        label = f"{'● ' if d.get('online') else '○ '}{d.get('name', 'Phone')}"
        yield pystray.MenuItem(label, pystray.Menu(pystray.MenuItem("Remove this phone", _remover(d))))


def _remover(d):
    # pystray only takes actions with exactly (icon, item): no extra default arguments
    def remove(icon, item):
        api("/api/do/device_remove", {"id": d["id"]})
        icon.notify(f"{d.get('name', 'The phone')} was removed. It must pair again to connect.", "Phone Deck")
    return remove


# ---------------------------------------------------------------- run
def run(supervise, stop):
    log = open(LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log
    print(time.strftime("\n%Y-%m-%d %H:%M:%S  Phone Deck starts (tray)"))

    def quit_(icon, item):
        stop()
        icon.stop()

    def restart(icon, item):
        stop(restart=True)

    def files(icon, item):
        p = Path.home() / "Downloads" / "Phone Deck"
        p.mkdir(parents=True, exist_ok=True)
        os.startfile(p)

    menu = pystray.Menu(
        pystray.MenuItem("Show QR code", lambda i, it: show_qr(), default=True),
        pystray.MenuItem("Phones", pystray.Menu(phones_menu)),
        pystray.MenuItem("Received files", files),
        pystray.MenuItem("Start with Windows", toggle_startup, checked=lambda it: startup_on()),
        pystray.MenuItem("Show log", lambda i, it: os.startfile(LOG)),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Restart", restart),
        pystray.MenuItem("Quit Phone Deck", quit_),
    )
    icon = pystray.Icon("phone-deck", icon_image(), "Phone Deck", menu)
    threading.Thread(target=lambda: (supervise(log), icon.stop()), daemon=True).start()
    icon.run()


if __name__ == "__main__" and "--qr" in sys.argv:
    _qr_window()
