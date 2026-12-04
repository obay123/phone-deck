"""Home Assistant: toggle lights and switches, run scripts and scenes.

Setup: in Home Assistant, Profile > Security > Long-lived access tokens > Create. Then write plugins/home_assistant.json:
{
  "url": "http://homeassistant.local:8123",
  "token": "...",
  "keys": [
    {"name": "Desk light", "entity": "light.desk", "icon": "💡"},
    {"name": "Movie time", "entity": "scene.movie", "icon": "🎬"}
  ]
}
"""
import json
import urllib.request
from pathlib import Path

NAME = "Home Assistant"
SETUP = "Make a long-lived token in Home Assistant, then write plugins/home_assistant.json (see the top of home_assistant.py)"
CONF = Path(__file__).with_suffix(".json")


def _conf():
    try:
        return json.loads(CONF.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _call(path, data=None):
    c = _conf()
    if not c.get("url") or not c.get("token"):
        raise RuntimeError("Set up plugins/home_assistant.json first")
    req = urllib.request.Request(c["url"].rstrip("/") + path, data=None if data is None else json.dumps(data).encode(),
                                 headers={"Authorization": "Bearer " + c["token"], "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=6) as r:
        return json.loads(r.read() or b"null")


def keys():
    return [{"id": k["entity"], "name": k.get("name", k["entity"]), "icon": k.get("icon", "🏠")}
            for k in _conf().get("keys", []) if k.get("entity")]


def run(entity):
    domain = entity.split(".")[0]
    service = {"script": "turn_on", "scene": "turn_on", "automation": "trigger", "button": "press"}.get(domain, "toggle")
    _call(f"/api/services/{domain}/{service}", {"entity_id": entity})
    return None


def live():
    out = {}
    for k in _conf().get("keys", [])[:10]:
        if k.get("entity", "").split(".")[0] in ("light", "switch", "fan"):
            try:
                out[k["entity"]] = _call("/api/states/" + k["entity"])["state"]
            except Exception:
                pass
    return out
