"""Загрузка плагинов Qt5 из ASCII-пути при кириллице в пути Windows."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path


def ensure_qt_plugins() -> Path | None:
    if os.name != "nt":
        return None

    try:
        import PyQt5
    except ImportError:
        return None

    source = Path(PyQt5.__file__).resolve().parent / "Qt5" / "plugins"
    if not source.is_dir() or str(source).isascii():
        return None

    roots = (os.getenv("PUBLIC", r"C:\Users\Public"), os.getenv("ProgramData", r"C:\ProgramData"),
             tempfile.gettempdir())
    for root in roots:
        if not root.isascii():
            continue
        target = Path(root) / "SciView" / "qtplugins"
        marker = target / ".source"
        try:
            if not marker.is_file() or marker.read_text("utf-8") != str(source):
                shutil.copytree(source, target, dirs_exist_ok=True)
                marker.write_text(str(source), encoding="utf-8")
        except OSError:
            continue
        os.environ["QT_PLUGIN_PATH"] = str(target)
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(target / "platforms")
        return target
    return None

def prepare_environment() -> None:
    if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
