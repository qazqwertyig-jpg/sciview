from __future__ import annotations

import sys
from typing import Any

from . import __app_name__, __version__
from .paths import icon_path
from .qt_plugins import ensure_qt_plugins, prepare_environment


def create_application(argv: list[str] | None = None) -> Any:
    # При кириллице в пути плагины нужно подготовить до импорта Qt.
    prepare_environment()
    ensure_qt_plugins()

    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QIcon
    from PyQt5.QtWidgets import QApplication

    from .ui.theme import APP_STYLESHEET

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName(__app_name__)
    app.setApplicationDisplayName(__app_name__)
    app.setApplicationVersion(__version__)
    app.setOrganizationName("BMSTU IU6")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)
    if icon := icon_path():
        app.setWindowIcon(QIcon(str(icon)))
    return app

def main(argv: list[str] | None = None) -> int:
    app = create_application(argv)
    from .ui.main_window import MainWindow

    window = MainWindow()
    window.show()
    return app.exec_()
