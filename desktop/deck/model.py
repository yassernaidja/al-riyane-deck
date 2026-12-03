"""Validated profiles and crash-safe, per-user configuration storage.

The board receives presentation metadata ONLY. Commands, URLs, and typed text
remain on the host computer. Loading a profile never executes it.
"""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit
import uuid

VERSION = "1.1.0"
PROTOCOL = 1
MAX_FILE_BYTES = 1_000_000
ICONS = tuple(json.loads(Path(__file__).with_name("icon_data.json").read_text()))
COLORS = ("#7244A3", "#EB4167", "#916AB0", "#55318D", "#B85A90", "#3C255F")
ACTION_TYPES = ("hotkey", "text", "media", "url", "app", "delay", "profile")
MEDIA = ("play_pause", "next", "previous", "volume_up", "volume_down", "mute")
NAMED_KEYS = {"ctrl", "alt", "shift", "win", "enter", "tab", "space", "esc", "backspace", "delete", "insert", "home", "end", "pageup", "pagedown", "up", "down", "left", "right", "printscreen", "capslock", "plus", "minus"}
NAMED_KEYS.update(f"f{i}" for i in range(1, 25))
NAMED_KEYS.update("abcdefghijklmnopqrstuvwxyz0123456789")
ALIASES = {"control":"ctrl", "windows":"win", "super":"win", "escape":"esc", "return":"enter", "pgup":"pageup", "pgdn":"pagedown", "del":"delete", "prtsc":"printscreen"}

class ValidationError(ValueError):
    """An actionable configuration error, safe to show directly in the UI."""

def parse_hotkey(value: str) -> list[str]:
    if not isinstance(value, str) or len(value) > 100:
        raise ValidationError("Enter a shortcut, for example ctrl+shift+m.")
    keys = [ALIASES.get(k.strip().lower(), k.strip().lower()) for k in value.split("+")]
    if not 1 <= len(keys) <= 5 or len(keys) != len(set(keys)) or any(k not in NAMED_KEYS for k in keys):
        raise ValidationError("Unsupported or repeated key. Use ctrl, alt, shift, win, A-Z, 0-9, F1-F24, or a named key.")
    main = [k for k in keys if k not in {"ctrl", "alt", "shift", "win"}]
    if len(main) != 1 or keys[-1] != main[0]:
        raise ValidationError("Put modifiers first and exactly one non-modifier key last, e.g. ctrl+shift+m.")
    return keys

def screen_char(ch):
    """Characters the CYD Tajawal subset can draw. Keep this matched with firmware deckScreenChar."""
    o = ord(ch)
    if 32 <= o <= 126:
        return True
    if o in (0x060C, 0x061B, 0x061F, 0x0640):
        return True
    if 0x0621 <= o <= 0x063A or 0x0641 <= o <= 0x064A:
        return True
    if 0x064B <= o <= 0x0652:
        return True
    return 0x0660 <= o <= 0x0669

def screen_text(value, name, limit):
    chars = list(value) if isinstance(value, str) else None
    visible = chars and any(not c.isspace() and not 0x064B <= ord(c) <= 0x0652 for c in chars)
    if chars is None or not visible or len(chars) > limit or any(not screen_char(c) for c in chars):
        raise ValidationError(f"{name} must be 1–{limit} English or Arabic characters.")
    return value

def bounded_text(value, name, limit, ascii_only=False, allow_empty=False):
    if not isinstance(value, str) or len(value) > limit or (not allow_empty and not value.strip()):
        raise ValidationError(f"{name} must contain {'0' if allow_empty else '1'}–{limit} characters.")
    if ascii_only and any(ord(c) < 32 or ord(c) > 126 for c in value):
        raise ValidationError(f"{name} supports printable English/ASCII characters on this firmware.")
    return value

def validate_action(action: dict, profile_ids: set[str]) -> dict:
    if not isinstance(action, dict) or action.get("type") not in ACTION_TYPES:
        raise ValidationError("Unknown action type.")
    kind = action["type"]
    a = {"type": kind}
    if kind == "hotkey":
        a["value"] = "+".join(parse_hotkey(action.get("value")))
    elif kind == "text":
        a["value"] = bounded_text(action.get("value"), "Typed text", 2000, allow_empty=True)
    elif kind == "media":
        if action.get("value") not in MEDIA:
            raise ValidationError("Unknown media command.")
        a["value"] = action["value"]
    elif kind == "url":
        value = bounded_text(action.get("value"), "URL", 2048)
        try:
            url = urlsplit(value)
            valid = url.scheme in {"https", "http"} and url.hostname and not url.username and not url.password
            _ = url.port
        except ValueError:
            valid = False
        if not valid or any(c.isspace() or ord(c) < 32 for c in value):
            raise ValidationError("Only complete http:// or https:// URLs without embedded credentials are allowed.")
        a["value"] = value
    elif kind == "app":
        path = bounded_text(action.get("value"), "Application path", 1024)
        if "\x00" in path or not re.match(r"^(?:[A-Za-z]:[\\/]|/)", path) or not path.lower().endswith(".exe"):
            raise ValidationError("Select a full local path to a Windows .exe; scripts and shell commands are not supported.")
        args = action.get("args", [])
        if not isinstance(args, list) or len(args) > 30 or any(not isinstance(x, str) or len(x) > 2048 or "\x00" in x for x in args):
            raise ValidationError("Arguments must be a JSON list of at most 30 strings.")
        a.update(value=path, args=args)
    elif kind == "delay":
        ms = action.get("ms")
        if type(ms) is not int or not 0 <= ms <= 10000:
            raise ValidationError("A delay must be an integer between 0 and 10000 milliseconds.")
        a["ms"] = ms
    elif kind == "profile":
        target = action.get("value")
        if not isinstance(target, str) or target not in profile_ids:
            raise ValidationError("The profile-switch destination does not exist.")
        a["value"] = target
    return a

def validate_config(config: dict) -> dict:
    if not isinstance(config, dict) or (type(config.get("schema")) is not int or config.get("schema") != 1):
        raise ValidationError("Unsupported configuration format. Expected schema 1.")
    profiles = config.get("profiles")
    if not isinstance(profiles, list) or not 1 <= len(profiles) <= 24:
        raise ValidationError("A configuration must have between 1 and 24 profiles.")
    ids = [p.get("id") for p in profiles if isinstance(p, dict)]
    if len(ids) != len(profiles) or any(not isinstance(i, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", i) for i in ids) or len(set(ids)) != len(ids):
        raise ValidationError("Profiles need unique IDs (1–32 letters, numbers, underscores or hyphens).")
    out = {"schema": 1, "active_profile": config.get("active_profile"), "profiles": []}
    if out["active_profile"] not in ids:
        raise ValidationError("The active profile does not exist.")
    for p in profiles:
        profile = {"id":p["id"], "name":screen_text(p.get("name"), "Profile name", 18), "buttons": []}
        buttons = p.get("buttons")
        if not isinstance(buttons, list) or len(buttons) != 6:
            raise ValidationError("Each profile must have exactly six buttons.")
        for b in buttons:
            if not isinstance(b, dict):
                raise ValidationError("Each button must be an object.")
            btn = {"label":screen_text(b.get("label"), "Button label", 12), "icon":b.get("icon"), "color":b.get("color")}
            if btn["icon"] not in ICONS:
                raise ValidationError("Choose a built-in icon.")
            if not isinstance(btn["color"],str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",btn["color"]):
                raise ValidationError("Use a color in #RRGGBB format.")
            btn["color"] = btn["color"].upper()
            bitmap = b.get("bitmap", "")
            if not isinstance(bitmap, str) or (bitmap and not re.fullmatch(r"[0-9a-fA-F]{256}", bitmap)):
                raise ValidationError("Custom icons must be a 32×32 monochrome bitmap (256 hex characters).")
            btn["bitmap"] = bitmap.lower()
            for trigger in ("tap", "hold"):
                actions = b.get(trigger, [])
                if not isinstance(actions, list) or len(actions) > 12:
                    raise ValidationError("A button can have up to 12 actions per trigger.")
                btn[trigger] = [validate_action(a, set(ids)) for a in actions]
                if sum(a.get("ms", 0) for a in btn[trigger]) > 30000:
                    raise ValidationError("Combined delays cannot exceed 30 seconds.")
                if any(a["type"] == "profile" for a in btn[trigger][:-1]):
                    raise ValidationError("Switch profile must be the last action in a sequence.")
            profile["buttons"].append(btn)
        out["profiles"].append(profile)
    brightness = config.get("brightness", 85)
    if type(brightness) is not int or not 15 <= brightness <= 100:
        raise ValidationError("Brightness must be an integer between 15 and 100.")
    out["brightness"] = brightness
    return out

def make_button(label, icon, color, action=None):
    return {"label":label,"icon":icon,"color":color,"bitmap":"","tap":[action] if action else [],"hold":[]}

def default_config():
    return validate_config({"schema":1,"brightness":85,"active_profile":"creator","profiles":[
        {"id":"creator","name":"Creator studio","buttons":[
            make_button("Mic toggle","mic",COLORS[0],{"type":"hotkey","value":"ctrl+shift+m"}),
            make_button("Record","record",COLORS[1],{"type":"hotkey","value":"ctrl+shift+r"}),
            make_button("Play / pause","play",COLORS[2],{"type":"media","value":"play_pause"}),
            make_button("Browser","browser",COLORS[3],{"type":"url","value":"https://www.google.com"}),
            make_button("Screenshot","camera",COLORS[4],{"type":"hotkey","value":"win+shift+s"}),
            make_button("Next profile","grid",COLORS[5],{"type":"profile","value":"focus"})]},
        {"id":"focus","name":"Focus mode","buttons":[
            make_button("Copy","copy",COLORS[0],{"type":"hotkey","value":"ctrl+c"}),
            make_button("Paste","folder",COLORS[1],{"type":"hotkey","value":"ctrl+v"}),
            make_button("Show desktop","monitor",COLORS[2],{"type":"hotkey","value":"win+d"}),
            make_button("Volume +","volume",COLORS[3],{"type":"media","value":"volume_up"}),
            make_button("Mute audio","mute",COLORS[4],{"type":"media","value":"mute"}),
            make_button("Studio","grid",COLORS[5],{"type":"profile","value":"creator"})]}
    ]})

def active_profile(config):
    return next(p for p in config["profiles"] if p["id"] == config["active_profile"])

def device_config(config, request_id, lang="en"):
    p = active_profile(config)
    return {"type":"config","request":request_id,"protocol":1,"lang":"ar" if lang=="ar" else "en","profile":p["id"],"name":p["name"],"brightness":config["brightness"],"buttons":[{k:b[k] for k in ("label","icon","color","bitmap")} for b in p["buttons"]]}

def config_directory():
    base = Path(os.environ.get("APPDATA", str(Path.home()/".config")))
    return base / "AlRiyaneDeck"

def read_config(path: Path):
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValidationError("The profile file is too large (maximum 1 MB).")
    try:
        return validate_config(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, UnicodeError, RecursionError) as exc:
        raise ValidationError(f"Invalid JSON profile file: {exc}") from exc

def write_config(path: Path, config):
    clean = validate_config(config)
    serialized = json.dumps(clean, indent=2, ensure_ascii=False) + "\n"
    if len(serialized.encode("utf-8")) > MAX_FILE_BYTES:
        raise ValidationError("The complete configuration exceeds the 1 MB profile-file limit.")
    path.parent.mkdir(parents=True,exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=".profile-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:
            f.write(serialized); f.flush(); os.fsync(f.fileno())
        os.replace(temp_name,path)
    finally:
        if os.path.exists(temp_name): os.unlink(temp_name)

def duplicate_profile(config, profile_id):
    out=copy.deepcopy(config)
    original=next(p for p in out["profiles"] if p["id"]==profile_id)
    p=copy.deepcopy(original);p["id"]=uuid.uuid4().hex[:12];p["name"]=(p["name"][:13]+" copy")[:18]
    out["profiles"].append(p);out["active_profile"]=p["id"]
    return validate_config(out)

def action_summary(a):
    if a["type"]=="delay": return f'Wait {a["ms"]} ms'
    if a["type"]=="text": return "Type: "+a["value"].replace("\n"," ↵ ")[:55]
    return a["type"].replace("_"," ").title()+": "+str(a.get("value",""))[:70]
