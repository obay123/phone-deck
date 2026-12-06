# Phone Deck plugins

Each `.py` file in this folder adds keys to the deck. Files starting with `_` are skipped.
A plugin runs on the PC with full rights, so only add plugins you trust.

```python
NAME = "My plugin"                                   # shown in Tools > Plugins
SETUP = "Put your token in plugins/my_plugin.json"   # optional hint
KEYS = [{"id": "hello", "name": "Say hello", "icon": "👋"}]   # or def keys(): return [...]

def run(key_id):                # called when a key is tapped; raise an error to show it on the phone
    return "Hello!"             # optional message for the phone

def live():                     # optional: text shown on keys, refreshed every 2 seconds
    return {"hello": "hi"}
```

After adding or changing a plugin: Tools > Plugins > Reload. Then add its keys in the deck's edit mode.

Included: `obs.py` (OBS Studio scenes, recording, streaming) and `home_assistant.py` (lights and scripts).
Spotify and other music players already work with the deck's music keys.
