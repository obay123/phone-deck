"""OBS Studio: switch scenes, start and stop recording or streaming (obs-websocket 5, built into OBS 28+).

Setup: OBS > Tools > WebSocket Server Settings > Enable. If you set a password, write it in plugins/obs.json:
{"port": 4455, "password": "..."}
"""
import base64
import hashlib
import json
import os
import socket
import struct
from pathlib import Path

NAME = "OBS Studio"
SETUP = "OBS > Tools > WebSocket Server Settings > Enable. Password (if any) goes in plugins/obs.json"
CONF = Path(__file__).with_suffix(".json")


def _conf():
    try:
        return json.loads(CONF.read_text(encoding="utf-8"))
    except Exception:
        return {}


class _WS:
    """Just enough of a WebSocket client for obs-websocket on this PC."""

    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=3)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
                        "Sec-WebSocket-Protocol: obswebsocket.json\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            c = self.s.recv(1024)
            if not c:
                raise OSError("OBS closed the connection")
            head += c
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise OSError("OBS refused the connection")
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def _n(self, n):
        while len(self.buf) < n:
            c = self.s.recv(65536)
            if not c:
                raise OSError("OBS closed the connection")
            self.buf += c
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recv(self):
        while True:
            a, b = self._n(2)
            n = b & 127
            if n == 126:
                n = struct.unpack(">H", self._n(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._n(8))[0]
            d = self._n(n)
            if a & 15 == 1:
                return json.loads(d)

    def send(self, o):
        d = json.dumps(o).encode()
        m = os.urandom(4)
        n = len(d)
        head = bytes([0x81, 0x80 | n]) if n < 126 else bytes([0x81, 0x80 | 126]) + struct.pack(">H", n)
        self.s.sendall(head + m + bytes(c ^ m[i % 4] for i, c in enumerate(d)))

    def close(self):
        self.s.close()


def _request(kind, data=None):
    c = _conf()
    try:
        ws = _WS(int(c.get("port", 4455)))
    except OSError:
        raise RuntimeError("OBS is not open, or its WebSocket server is off (OBS > Tools > WebSocket Server Settings)")
    try:
        hello = ws.recv()["d"]
        ident = {"rpcVersion": 1}
        if hello.get("authentication"):
            pw = c.get("password")
            if not pw:
                raise RuntimeError("OBS asks for a password: put it in plugins/obs.json")
            a = hello["authentication"]
            secret = base64.b64encode(hashlib.sha256((pw + a["salt"]).encode()).digest()).decode()
            ident["authentication"] = base64.b64encode(hashlib.sha256((secret + a["challenge"]).encode()).digest()).decode()
        ws.send({"op": 1, "d": ident})
        ws.recv()  # Identified
        ws.send({"op": 6, "d": {"requestType": kind, "requestId": "deck", "requestData": data or {}}})
        while True:
            m = ws.recv()
            if m.get("op") == 7:
                st = m["d"]["requestStatus"]
                if not st.get("result"):
                    raise RuntimeError(st.get("comment") or "OBS said no")
                return m["d"].get("responseData") or {}
    finally:
        ws.close()


def keys():
    out = [{"id": "rec", "name": "Record", "icon": "⏺"}, {"id": "stream", "name": "Stream", "icon": "📡"},
           {"id": "mute_mic", "name": "OBS mic", "icon": "🎙"}]
    try:
        for s in _request("GetSceneList").get("scenes", [])[::-1][:12]:
            out.append({"id": "scene:" + s["sceneName"], "name": s["sceneName"], "icon": "🎬"})
    except Exception:
        pass
    return out


def run(key):
    if key == "rec":
        r = _request("ToggleRecord")
        return "Recording" if r.get("outputActive") else "Recording stopped"
    if key == "stream":
        r = _request("ToggleStream")
        return "Live" if r.get("outputActive") else "Stream stopped"
    if key == "mute_mic":
        inputs = _request("GetSpecialInputs")
        mic = inputs.get("mic1")
        if not mic:
            raise RuntimeError("OBS has no mic set (Settings > Audio)")
        r = _request("ToggleInputMute", {"inputName": mic})
        return "OBS mic off" if r.get("inputMuted") else "OBS mic on"
    if key.startswith("scene:"):
        _request("SetCurrentProgramScene", {"sceneName": key[6:]})
        return key[6:]
    raise RuntimeError("unknown OBS key")
