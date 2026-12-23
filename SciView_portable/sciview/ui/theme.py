from PyQt5.QtWidgets import QVBoxLayout

ACCENT, ACCENT_DARK, ACCENT_LIGHT = "#2f6feb", "#1d4ed8", "#e8f0fe"
TEXT, MUTED, ERROR = "#1f2d3d", "#61718a", "#c0392b"
BORDER, BACKGROUND, PANEL = "#d7dfea", "#f4f7fb", "#ffffff"
WARNING_BG, WARNING_BORDER, WARNING_TEXT = "#fff6dd", "#e8c96a", "#7a5a00"

APP_STYLESHEET = f"""
QMainWindow, QDialog {{ background: {BACKGROUND}; }}
QWidget {{ color: {TEXT}; font-family: "Segoe UI", "Inter", "Arial", sans-serif; font-size: 13px; }}
QMenuBar {{ background: {PANEL}; border-bottom: 1px solid {BORDER}; padding: 2px 6px; }}
QMenuBar::item {{ padding: 6px 10px; background: transparent; border-radius: 4px; }}
QMenuBar::item:selected, QMenu::item:selected {{ background: {ACCENT_LIGHT}; color: {ACCENT_DARK}; }}
QMenu {{ background: {PANEL}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 26px 6px 22px; border-radius: 4px; }}
QToolBar {{ background: {PANEL}; border: none; border-bottom: 1px solid {BORDER}; spacing: 4px; padding: 4px 8px; }}
QToolButton {{ padding: 6px 10px; border-radius: 5px; background: transparent; }}
QToolButton:hover, QListWidget::item:hover {{ background: {ACCENT_LIGHT}; }}
QLineEdit, QSpinBox, QComboBox, QListWidget, QPushButton, QTableView {{
    background: {PANEL}; border: 1px solid {BORDER}; border-radius: 6px;
}}
QLineEdit, QSpinBox, QComboBox {{ padding: 6px 8px; selection-background-color: {ACCENT}; }}
QLineEdit:focus, QSpinBox:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QListWidget {{ padding: 4px; }}
QListWidget::item {{ padding: 3px 2px; border-radius: 3px; }}
QPushButton {{ padding: 7px 14px; }}
QPushButton:hover {{ background: {ACCENT_LIGHT}; border-color: {ACCENT}; }}
QPushButton:pressed {{ background: #d8e6fd; }}
QLineEdit:disabled, QSpinBox:disabled, QComboBox:disabled, QListWidget:disabled, QPushButton:disabled {{
    background: #eef2f7; color: #98a5b8;
}}
QPushButton:disabled {{ border-color: #e2e8f0; }}
QPushButton#primaryButton {{
    background: {ACCENT}; border: 1px solid {ACCENT_DARK}; color: white;
    font-weight: 600; padding: 8px 14px;
}}
QPushButton#primaryButton:hover {{ background: {ACCENT_DARK}; }}
QPushButton#primaryButton:disabled {{ background: #a9bde0; border-color: #a9bde0; color: #f3f6fb; }}
QTableView {{
    alternate-background-color: #f8fafd; gridline-color: #edf1f7;
    selection-background-color: {ACCENT_LIGHT}; selection-color: {TEXT};
}}
QHeaderView::section {{
    background: #f1f5fa; color: {MUTED}; font-weight: 600; padding: 7px 8px;
    border: none; border-bottom: 1px solid {BORDER}; border-right: 1px solid #edf1f7;
}}
QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; background: {PANEL}; top: -1px; }}
QTabBar::tab {{
    background: transparent; color: {MUTED}; padding: 9px 18px; border: 1px solid transparent;
    border-top-left-radius: 7px; border-top-right-radius: 7px; margin-right: 2px; font-weight: 600;
}}
QTabBar::tab:selected {{
    background: {PANEL}; color: {ACCENT_DARK}; border: 1px solid {BORDER};
    border-bottom-color: {PANEL};
}}
QTabBar::tab:hover:!selected {{ color: {ACCENT_DARK}; }}
QStatusBar {{ background: {PANEL}; border-top: 1px solid {BORDER}; color: {MUTED}; }}
QStatusBar QLabel {{ color: {MUTED}; padding: 0 8px; }}
QProgressBar {{
    border: 1px solid {BORDER}; border-radius: 5px; background: #eef2f7; height: 12px;
    max-width: 150px;
}}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}
QLabel#brandTitle {{ font-size: 22px; font-weight: 700; color: {TEXT}; }}
QLabel#brandSubtitle, QLabel#hintLabel {{ color: {MUTED}; font-size: 12px; }}
QLabel#errorLabel {{ color: {ERROR}; font-size: 12px; }}
QLabel#banner {{
    background: {WARNING_BG}; border: 1px solid {WARNING_BORDER}; border-radius: 6px;
    color: {WARNING_TEXT}; padding: 8px 12px;
}}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #c7d2e2; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #aab9cf; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollArea {{ border: none; background: transparent; }}
"""

def vertical_layout(parent, margins, spacing):
    layout = QVBoxLayout(parent, spacing=spacing)
    layout.setContentsMargins(*margins)
    return layout
