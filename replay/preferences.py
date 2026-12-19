"""Per-user display settings and simulation scopes. Never modify agent settings."""

import json
import os
import tempfile
from pathlib import Path

from .inventory import Problem, linked

SETTINGS = Path.home() / ".skillhub-replay" / "preferences.json"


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
    if linked(SETTINGS.parent) or (SETTINGS.exists() and linked(SETTINGS)):
        raise Problem("Choose a non-linked preference directory.")
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf8", dir=SETTINGS.parent, delete=False
    ) as f:
        path = Path(f.name)
        json.dump(data, f)
    try:
        os.replace(path, SETTINGS)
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
