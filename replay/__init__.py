"""SkillHub Replay. Offline preview for local agent skills."""

import sys
from pathlib import Path

__version__ = "2.1.1"
PREVIEW_VERSION = "2.1.1"
PREVIEW = (
    bool(getattr(sys, "frozen", False))
    and Path(sys.executable).stem.casefold() == "replaypreview"
)
APP_NAME = "SkillHub Replay Preview" if PREVIEW else "SkillHub Replay"
