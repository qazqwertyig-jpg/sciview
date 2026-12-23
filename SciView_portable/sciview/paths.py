from __future__ import annotations

import sys
from pathlib import Path


def resource_path(name: str) -> Path:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = Path(sys._MEIPASS)  # type: ignore[attr-defined]
        candidate = base / "sciview" / "resources" / name
        return candidate if candidate.exists() else base / name
    return Path(__file__).resolve().parent / "resources" / name

def help_html_path() -> Path:
    return resource_path("help.html")

def icon_path() -> Path | None:
    path = resource_path("icon.png")
    return path if path.exists() else None
