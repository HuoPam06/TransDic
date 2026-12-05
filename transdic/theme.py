"""He thong giao dien sang/doi, tu dong theo Windows.

Van de goc: Qt lay bang mau theo che do he thong. Windows o dark mode thi
QPalette.Text la mau trang; neu stylesheet chi ep nen trang ma khong ep mau chu
se ra chu trang tren nen trang. Vi vay moi mau deu duoc khai bao tuong minh.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

# Co chu mac dinh (px). Nguoi dung chinh duoc trong khoang MIN..MAX.
DEFAULT_FONT_PX = 15
MIN_FONT_PX = 11
MAX_FONT_PX = 24

LIGHT = {
    "window": "#f3f5f8",
    "surface": "#ffffff",
    "border": "#dbe0e6",
    "text": "#1f2933",
    "muted": "#5a6472",
    "faint": "#98a2b3",
    "primary": "#2563eb",
    "primary_hover": "#1d4ed8",
    "primary_off": "#cbd5e1",
    "primary_off_text": "#475569",
    "primary_text": "#ffffff",
    "hover": "#eef2f7",
    "pressed": "#e2e8f0",
    "disabled_bg": "#f7f9fc",
    "track": "#e6ebf2",
    "selection": "#bfdbfe",
    "selection_text": "#1f2933",
}

DARK = {
    "window": "#191b1f",
    "surface": "#232529",
    "border": "#35383e",
    "text": "#e8eaed",
    "muted": "#98a0aa",
    "faint": "#6b747e",
    "primary": "#2563eb",
    "primary_hover": "#1d4ed8",
    "primary_off": "#2a3342",
    "primary_off_text": "#98a2b3",
    "primary_text": "#ffffff",
    "hover": "#2c2f35",
    "pressed": "#363a41",
    "disabled_bg": "#1e2126",
    "track": "#2c2f35",
    "selection": "#1e4a7a",
    "selection_text": "#e8eaed",
}

TEMPLATE = """
QWidget {{
    font-size: {font_px}px;
    color: {text};
}}

QMainWindow, QDialog {{ background: {window}; }}

QFrame#pane {{
    background: {surface};
    border: 1px solid {border};
    border-radius: 8px;
}}

QLabel#paneTitle {{
    font-weight: 600;
    color: {muted};
    padding-left: 4px;
}}

QLabel#info {{ color: {muted}; }}

QPlainTextEdit {{
    background: {surface};
    color: {text};
    border: none;
    padding: 8px 10px;
    selection-background-color: {selection};
    selection-color: {selection_text};
}}
QPlainTextEdit:focus {{ border: none; }}
QPlainTextEdit[readOnly="true"] {{ background: {surface}; color: {text}; }}

QPushButton {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 6px 14px;
}}
QPushButton:hover {{ background: {hover}; }}
QPushButton:pressed {{ background: {pressed}; }}
QPushButton:disabled {{
    color: {faint};
    background: {disabled_bg};
    border-color: {border};
}}
QPushButton:focus {{ border: 1px solid {primary}; }}

QPushButton#primary {{
    background: {primary};
    color: {primary_text};
    border: none;
    font-weight: 600;
}}
QPushButton#primary:hover {{ background: {primary_hover}; }}
QPushButton#primary:focus {{ background: {primary_hover}; }}
QPushButton#primary:disabled {{ background: {primary_off}; color: {primary_off_text}; }}

QComboBox {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    border-radius: 6px;
    padding: 5px 10px;
}}
QComboBox:hover {{ background: {hover}; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    selection-background-color: {selection};
    selection-color: {selection_text};
    outline: none;
}}

QCheckBox {{ color: {text}; spacing: 6px; }}
QCheckBox::indicator {{
    width: 15px; height: 15px;
    border: 1px solid {border};
    border-radius: 3px;
    background: {surface};
}}
QCheckBox::indicator:checked {{
    background: {primary};
    border-color: {primary};
}}

QProgressBar {{
    border: none;
    background: {track};
    border-radius: 3px;
}}
QProgressBar::chunk {{ background: {primary}; border-radius: 3px; }}

QSplitter::handle {{ background: transparent; width: 10px; }}

QStatusBar {{
    background: {window};
    color: {muted};
}}
QStatusBar::item {{ border: none; }}

QToolTip {{
    background: {surface};
    color: {text};
    border: 1px solid {border};
    padding: 4px 6px;
}}

QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 2px;
}}
QScrollBar::handle:vertical {{
    background: {border};
    border-radius: 5px;
    min-height: 28px;
}}
QScrollBar::handle:vertical:hover {{ background: {faint}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}

QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
    margin: 2px;
}}
QScrollBar::handle:horizontal {{
    background: {border};
    border-radius: 5px;
    min-width: 28px;
}}
QScrollBar::handle:horizontal:hover {{ background: {faint}; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: none; }}

QMessageBox {{ background: {window}; }}
QMessageBox QLabel {{ color: {text}; }}
"""


def system_is_dark(app: QApplication | None = None) -> bool:
    """Doc che do sang/doi cua he thong. Mac dinh coi la sang."""
    app = app or QApplication.instance()
    if app is None:
        return False
    try:
        hints = app.styleHints()
        try:
            hints.colorSchemeChanged.disconnect()
        except (RuntimeError, TypeError):
            pass
        scheme = hints.colorScheme()
    except (AttributeError, RuntimeError):
        return False
    if scheme == Qt.ColorScheme.Dark:
        return True
    if scheme == Qt.ColorScheme.Light:
        return False
    # Khong xac dinh: suy tu mau nen cua palette.
    return app.palette().color(QPalette.Window).lightness() < 128


def build_stylesheet(dark: bool, font_px: int = 15) -> str:
    colors = DARK if dark else LIGHT
    return TEMPLATE.format(font_px=font_px, **colors)


def apply_theme(app: QApplication, dark: bool, font_px: int = 15) -> None:
    """Ap dung bang mau tuong minh cho ca palette lan stylesheet."""
    colors = DARK if dark else LIGHT

    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor(colors["window"]))
    palette.setColor(QPalette.WindowText, QColor(colors["text"]))
    palette.setColor(QPalette.Base, QColor(colors["surface"]))
    palette.setColor(QPalette.AlternateBase, QColor(colors["hover"]))
    palette.setColor(QPalette.Text, QColor(colors["text"]))
    palette.setColor(QPalette.Button, QColor(colors["surface"]))
    palette.setColor(QPalette.ButtonText, QColor(colors["text"]))
    palette.setColor(QPalette.ToolTipBase, QColor(colors["surface"]))
    palette.setColor(QPalette.ToolTipText, QColor(colors["text"]))
    palette.setColor(QPalette.Highlight, QColor(colors["selection"]))
    palette.setColor(QPalette.HighlightedText, QColor(colors["selection_text"]))
    palette.setColor(QPalette.PlaceholderText, QColor(colors["faint"]))
    palette.setColor(QPalette.Disabled, QPalette.Text, QColor(colors["faint"]))
    palette.setColor(
        QPalette.Disabled, QPalette.WindowText, QColor(colors["faint"])
    )
    palette.setColor(
        QPalette.Disabled, QPalette.ButtonText, QColor(colors["faint"])
    )
    app.setPalette(palette)
    app.setStyleSheet(build_stylesheet(dark, font_px))
    # Dong bo font he thong de hop thoai (QMessageBox) cung to len.
    font = app.font()
    font.setPointSize(max(8, round(font_px * 0.75)))
    app.setFont(font)
