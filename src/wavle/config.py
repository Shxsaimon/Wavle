"""Application paths and persisted user settings."""

import os
import sys
from pathlib import Path

from .constants import APP_NAME


APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2]
)


def settings_file():
    base = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    return base / APP_NAME / "settings.json"
