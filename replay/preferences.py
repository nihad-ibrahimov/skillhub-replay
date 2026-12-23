"""Per-user display settings and simulation scopes. Never modify agent settings."""

import json
import os
import tempfile
from pathlib import Path

from . import PREVIEW
from .inventory import Problem, linked


def settings_path(home, preview):
    folder = ".skillhub-replay-preview" if preview else ".skillhub-replay"
    return home / folder / "preferences.json"


SETTINGS = settings_path(Path.home(), PREVIEW)


def read():
    try:
        data = json.loads(SETTINGS.read_text("utf-8"))
        profiles = data.get("profiles", {})
        if not isinstance(profiles, dict):
            profiles = {}
        return {
            "dark": data.get("dark") is True,
            "profiles": {
                k: v
                for k, v in profiles.items()
                if isinstance(v, list) and all(isinstance(x, str) for x in v)
            },
        }
    except (OSError, ValueError, AttributeError, RecursionError):
        return {"dark": False, "profiles": {}}


def save(data):
    SETTINGS.parent.mkdir(exist_ok=True)
    save_json(SETTINGS, data)


def save_json(target, data):
    if linked(target.parent) or (target.exists() and linked(target)):
        raise Problem("Choose an ordinary local directory and file.")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf8", dir=target.parent, delete=False
    ) as f:
        path = Path(f.name)
        json.dump(data, f, ensure_ascii=False, indent=2)
    try:
        os.replace(path, target)
    finally:
        path.unlink(missing_ok=True)


def profiles(items, custom):
    groups = {
        "Coding": "code python developer frontend debug repository testing",
        "Research": "research sources citation search documents study",
        "Design": "design interface visual image layout accessibility",
    }
    return {
        **{
            k: [
                key
                for key, p in items.items()
                if any(
                    w in (p.name + " " + str(p.meta.get("description", ""))).lower()
                    for w in words.split()
                )
            ]
            for k, words in groups.items()
        },
        **custom,
    }
