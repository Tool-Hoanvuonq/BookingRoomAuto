# -*- coding: utf-8 -*-
"""
ui_qt.theme - Dark/Light Theme Styling, Palette, and Booking Table Columns
Ported 100% from Yuno OrderFast Pro PyQt5 Design System.
"""
import os
import re as _re
from PyQt5.QtWidgets import (
    QComboBox, QListView, QSpinBox, QApplication, QCheckBox, QWidget as _QWidget, QDialog as _QDialog
)
from PyQt5.QtCore import QPoint, Qt, QPropertyAnimation, pyqtProperty, QObject as _QObject, QEvent as _QEvent
from PyQt5.QtGui import QPainter, QBrush, QColor, QCursor, QPalette as _QPalette

APP_NAME = "BookingRoomAuto"
APP_SUBTITLE = "Vinpearl & CloudHMS Auto Booking Pro"
APP_VERSION = "2.1.0"

ASSETS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "assets")).replace("\\", "/")
ARROW_DOWN_PATH = f"{ASSETS_DIR}/arrow_down.png"
ARROW_DOWN_HOVER_PATH = f"{ASSETS_DIR}/arrow_down_hover.png"
ARROW_UP_PATH = f"{ASSETS_DIR}/arrow_up.png"
ARROW_UP_HOVER_PATH = f"{ASSETS_DIR}/arrow_up_hover.png"

THEME_STYLE = """
QMainWindow {
    background-color: #171717;
}
QWidget {
    background-color: #171717;
    color: #E2E8F0;
    font-family: -apple-system, 'SF Pro Text', 'Segoe UI', 'Helvetica Neue', Arial, 'Apple Color Emoji', sans-serif;
    font-size: 13px;
}
QLabel {
    background-color: transparent;
    color: #FFFFFF;
}
QCheckBox {
    background-color: transparent;
    color: #E2E8F0;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1.5px solid #475569;
    border-radius: 4px;
    background-color: #171717;
}
QCheckBox::indicator:hover {
    border-color: #38BDF8;
}
QCheckBox::indicator:checked {
    background-color: #2563EB;
    border: 1.5px solid #3B82F6;
}

/* Main Window Frame */
#main_window_frame {
    background-color: #171717;
    border: none;
}

/* Top Navigation Bar Styling */
#top_nav_bar {
    background-color: #171717;
    border-bottom: 1px solid #262626;
    padding: 6px 16px;
}
#nav_indicator {
    background-color: #2563EB;
    border-radius: 7px;
}
QPushButton.nav-btn {
    background-color: transparent;
    color: #94A3B8;
    text-align: center;
    padding: 6px 14px;
    border: none;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
}
QPushButton.nav-btn:hover {
    background-color: rgba(255, 255, 255, 0.05);
    color: #F8FAFC;
}
QPushButton.nav-btn-active {
    background-color: transparent;
    color: #FFFFFF;
    text-align: center;
    padding: 6px 14px;
    border: none;
    border-radius: 7px;
    font-size: 12px;
    font-weight: 600;
}
#status_card {
    background-color: #1F1F1F;
    border: 1px solid #2E2E2E;
    border-radius: 10px;
    padding: 10px 12px;
}

/* Top Buttons */
QPushButton.top-btn {
    background-color: #262626;
    border: 1px solid #333333;
    color: #E2E8F0;
    border-radius: 6px;
    padding: 5px 10px;
    font-size: 11.5px;
    font-weight: 500;
}
QPushButton.top-btn:hover {
    background-color: #2E2E2E;
    border-color: #3B82F6;
}

/* Action Toolbar Buttons */
QPushButton.btn-green {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton.btn-green:hover {
    background-color: #059669;
}
QPushButton.btn-blue {
    background-color: #3B82F6;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton.btn-blue:hover {
    background-color: #2563EB;
}
QPushButton.btn-red {
    background-color: #EF4444;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton.btn-red:hover {
    background-color: #DC2626;
}
QPushButton.btn-teal {
    background-color: #0D9488;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 18px;
    font-weight: bold;
}
QPushButton.btn-teal:hover {
    background-color: #0F766E;
}
QPushButton.btn-purple {
    background-color: #6366F1;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: bold;
}
QPushButton.btn-purple:hover {
    background-color: #4F46E5;
}
QPushButton.btn-dark {
    background-color: #262626;
    border: 1px solid #333333;
    color: #E2E8F0;
    border-radius: 7px;
    padding: 8px 15px;
    font-weight: 500;
}
QPushButton.btn-dark:hover {
    background-color: #2E2E2E;
    border-color: #475569;
}

/* Screen Content Cards */
.screen-card {
    background-color: #1F1F1F;
    border: 1px solid #2E2E2E;
    border-radius: 10px;
    padding: 18px;
}
.screen-card QLabel {
    background-color: transparent;
    color: #FFFFFF;
}

/* Form Inputs */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QTimeEdit, QDateEdit {
    background-color: #171717;
    border: 1px solid #2E2E2E;
    border-radius: 7px;
    padding: 0px 12px;
    min-height: 36px;
    height: 36px;
    color: #FFFFFF;
    selection-background-color: #2563EB;
    font-size: 13px;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus, QTimeEdit:focus, QDateEdit:focus {
    border: 1px solid #2563EB;
    background-color: #1F1F1F;
}
QComboBox {
    combobox-popup: 0;
    padding-left: 12px;
    padding-right: 32px;
}
QComboBox:hover {
    border-color: #383838;
    background-color: #1C1C1C;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 28px;
    border-left: none;
    background: transparent;
}
QComboBox::down-arrow {
    image: url("{ARROW_DOWN_PATH}");
    width: 12px;
    height: 12px;
    margin-right: 8px;
}
QComboBox::down-arrow:hover, QComboBox::down-arrow:on {
    image: url("{ARROW_DOWN_HOVER_PATH}");
}
QSpinBox, QDoubleSpinBox, QTimeEdit, QDateEdit {
    padding-right: 22px;
}
QSpinBox::up-button, QDoubleSpinBox::up-button, QTimeEdit::up-button, QDateEdit::up-button {
    subcontrol-origin: border;
    subcontrol-position: top right;
    width: 18px;
    border-left: 1px solid #2E2E2E;
    border-bottom: 1px solid #2E2E2E;
    border-top-right-radius: 7px;
    background: #1C1C1C;
}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow, QTimeEdit::up-arrow, QDateEdit::up-arrow {
    image: url("{ARROW_UP_PATH}");
    width: 8px;
    height: 8px;
}
QSpinBox::down-button, QDoubleSpinBox::down-button, QTimeEdit::down-button, QDateEdit::down-button {
    subcontrol-origin: border;
    subcontrol-position: bottom right;
    width: 18px;
    border-left: 1px solid #2E2E2E;
    border-bottom-right-radius: 7px;
    background: #1C1C1C;
}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow, QTimeEdit::down-arrow, QDateEdit::down-arrow {
    image: url("{ARROW_DOWN_PATH}");
    width: 8px;
    height: 8px;
}

/* Table Styling */
QTableWidget {
    background-color: #1F1F1F;
    border: 1px solid #2E2E2E;
    border-radius: 8px;
    gridline-color: #262626;
    selection-background-color: #2E2E2E;
    selection-color: #FFFFFF;
    outline: none;
}
QTableCornerButton::section {
    background-color: #1F1F1F;
    border: none;
    border-bottom: 1px solid #2E2E2E;
    border-right: 1px solid #262626;
}
QHeaderView {
    background-color: #1F1F1F;
    border: none;
}
QHeaderView::section {
    background-color: #1F1F1F;
    color: #94A3B8;
    padding: 7px 8px;
    border: none;
    border-bottom: 1px solid #2E2E2E;
    border-right: 1px solid #262626;
    font-weight: 600;
    font-size: 12px;
}
QTableWidget::item {
    border-bottom: 1px solid #262626;
    padding: 2px 6px;
    color: #F1F5F9;
}
QTableWidget::item:hover {
    background-color: #262626;
}
QTableWidget::item:selected {
    background-color: #2E2E2E;
    color: #FFFFFF;
}
QTableWidget QWidget {
    background-color: transparent;
}

/* Action button inside table cells */
QPushButton.table-action-btn {
    background-color: #262626;
    border: 1px solid #383838;
    color: #93C5FD;
    border-radius: 4px;
    padding: 1px 8px;
    font-size: 11.5px;
    font-weight: 600;
}
QPushButton.table-action-btn:hover {
    background-color: #2563EB;
    border-color: #3B82F6;
    color: #FFFFFF;
}

/* Modern Dark Scrollbars */
QScrollBar:vertical {
    background: #171717;
    width: 8px;
    margin: 0px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background: #2E2E2E;
    min-height: 20px;
    border-radius: 4px;
}
QScrollBar::handle:vertical:hover {
    background: #3B82F6;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
    background: none;
    border: none;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: #171717;
    border: none;
}
QScrollBar:horizontal {
    background: #171717;
    height: 8px;
    margin: 0px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background: #2E2E2E;
    min-width: 20px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal:hover {
    background: #3B82F6;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
    background: none;
    border: none;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: #171717;
    border: none;
}

/* Context Menu */
QMenu {
    background-color: #1F1F1F;
    border: 1px solid #2E2E2E;
    border-radius: 8px;
    padding: 6px 4px;
    color: #E2E8F0;
    font-size: 12.5px;
}
QMenu::item {
    background-color: transparent;
    padding: 7px 22px 7px 10px;
    border-radius: 5px;
    margin: 2px 3px;
    color: #E2E8F0;
}
QMenu::item:selected {
    background-color: #262626;
    color: #60A5FA;
}
QMenu::separator {
    height: 1px;
    background-color: #2E2E2E;
    margin: 4px 6px;
}

/* Console Log Panel */
#console_container {
    background-color: #171717;
    border: 1px solid #2E2E2E;
    border-radius: 10px;
}
#console_header {
    background-color: #1F1F1F;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    border-bottom: 1px solid #2E2E2E;
    padding: 8px 14px;
}
QTextEdit#txt_console {
    background-color: #141414;
    border: none;
    border-bottom-left-radius: 9px;
    border-bottom-right-radius: 9px;
    color: #E2E8F0;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 10px;
}

/* Bottom Stats Bar */
#bottom_bar {
    background-color: #171717;
    border-top: 1px solid #262626;
    padding: 7px 16px;
    color: #94A3B8;
    font-size: 12px;
}
"""

THEME_STYLE = (
    THEME_STYLE.replace("{ARROW_DOWN_PATH}", ARROW_DOWN_PATH)
    .replace("{ARROW_DOWN_HOVER_PATH}", ARROW_DOWN_HOVER_PATH)
    .replace("{ARROW_UP_PATH}", ARROW_UP_PATH)
    .replace("{ARROW_UP_HOVER_PATH}", ARROW_UP_HOVER_PATH)
)

# Cột chuẩn cho bảng tác vụ săn phòng BookingRoomAuto
BOOKING_COLUMNS = [
    ("#", 48),                  # 0: STT + chấm trạng thái
    ("✔", 36),                  # 1: Checkbox chọn tác vụ
    ("Trạng thái", 128),        # 2: Sẵn sàng / Đang săn / Chờ lịch / Thành công / Lỗi
    ("Lịch & Giờ", 118),        # 3: Chạy ngay hoặc Hẹn giờ HH:MM:SS
    ("Tài khoản", 190),         # 4: Email Vinpearl
    ("Khách sạn", 220),         # 5: Danh sách KS mục tiêu (Stretch)
    ("Check-in", 100),          # 6: YYYY-MM-DD
    ("Check-out", 100),         # 7: YYYY-MM-DD
    ("Khách / Phòng", 112),     # 8: 2NL · 0TE · 1P
    ("Villa Owner", 120),       # 9: Owner ID / Auto 2026
    ("Người đặt", 130),         # 10: Booker name
    ("Tốc độ", 96),             # 11: 0.01s · 25W
    ("Kết quả", 170),           # 12: Mã đặt phòng / lỗi
]

DEFAULT_HIDDEN_COLUMNS = []


class NoWheelComboBox(QComboBox):
    """QComboBox chặn lăn chuột khi đóng + popup luôn vừa khít màn hình."""
    def __init__(self, parent=None):
        super().__init__(parent)
        v = QListView(self)
        v.setMouseTracking(True)
        self.setView(v)
        self.setMaxVisibleItems(16)

    def wheelEvent(self, e):
        e.ignore()

    def _apply_popup_theme(self):
        v = self.view()
        if not v:
            return
        is_light = (get_current_theme() == "light")
        bg = "#FFFFFF" if is_light else "#1A1A1D"
        bd = "#CBD5E1" if is_light else "#334155"
        fg = "#0F172A" if is_light else "#F1F5F9"
        v.setStyleSheet(f"""
            QListView {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {bd};
                border-radius: 6px;
                padding: 3px;
                outline: none;
                selection-background-color: #2563EB;
                selection-color: #FFFFFF;
            }}
            QListView::item {{
                min-height: 26px;
                padding: 4px 10px;
                border-radius: 4px;
                background-color: {bg};
                color: {fg};
            }}
            QListView::item:hover, QListView::item:selected {{
                background-color: #2563EB;
                color: #FFFFFF;
            }}
        """)

    def showPopup(self):
        self._apply_popup_theme()
        super().showPopup()


class NoWheelSpinBox(QSpinBox):
    def wheelEvent(self, e):
        if not self.hasFocus():
            e.ignore()
        else:
            super().wheelEvent(e)


class AnimatedToggle(QCheckBox):
    """Toggle switch kiểu iOS/macOS phẳng hiện đại."""
    def __init__(self, parent=None, checked=False):
        super().__init__(parent)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setFixedSize(46, 26)
        self._thumb_position = 23 if checked else 3
        self.setChecked(checked)
        self.stateChanged.connect(self._on_state_changed)

    def _on_state_changed(self, state):
        target = 23 if self.isChecked() else 3
        self._anim = QPropertyAnimation(self, b"thumb_position")
        self._anim.setDuration(120)
        self._anim.setStartValue(self._thumb_position)
        self._anim.setEndValue(target)
        self._anim.start()

    @pyqtProperty(int)
    def thumb_position(self):
        return self._thumb_position

    @thumb_position.setter
    def thumb_position(self, pos):
        self._thumb_position = pos
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        if self.isChecked():
            bg_color = QColor("#2563EB")
        else:
            bg_color = QColor("#CBD5E1") if get_current_theme() == "light" else QColor("#2E3138")
        p.setBrush(QBrush(bg_color))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 1, 46, 24, 12, 12)
        p.setBrush(QBrush(QColor("#FFFFFF")))
        p.drawEllipse(self._thumb_position, 3, 20, 20)
        p.end()


# ==============================================================================
# LIGHT / DARK MODE ENGINE
# ==============================================================================
_CURRENT_THEME = "dark"
_THEME_FILTER_INSTANCE = None

_DARK_TO_LIGHT_SURFACE = {
    "#121214": "#F1F5F9",
    "#141414": "#F1F5F9",
    "#171717": "#F8FAFC",
    "#18181B": "#F8FAFC",
    "#1A1A1A": "#FFFFFF",
    "#1C1C1C": "#F1F5F9",
    "#1E2028": "#FFFFFF",
    "#1E293B": "#E2E8F0",
    "#1F1F1F": "#FFFFFF",
    "#202024": "#FFFFFF",
    "#242731": "#F1F5F9",
    "#252834": "#F1F5F9",
    "#262626": "#E2E8F0",
    "#27272A": "#E2E8F0",
    "#2E2E2E": "#CBD5E1",
    "#333333": "#CBD5E1",
    "#334155": "#CBD5E1",
    "#383838": "#94A3B8",
    "#475569": "#94A3B8",
    "#4A4A4A": "#94A3B8",
    "#064E3B": "#DCFCE7",
    "#381518": "#FEE2E2",
    "#7F1D1D": "#FECACA",
}

_DARK_TO_LIGHT_TEXT = {
    "#FFFFFF": "#0F172A",
    "#F8FAFC": "#0F172A",
    "#F1F5F9": "#0F172A",
    "#E2E8F0": "#1E293B",
    "#CBD5E1": "#334155",
    "#94A3B8": "#475569",
    "#38BDF8": "#0284C7",
    "#34D399": "#047857",
    "#FBBF24": "#B45309",
    "#F87171": "#DC2626",
    "#93C5FD": "#1D4ED8",
    "#60A5FA": "#2563EB",
}

_ACCENT_BG_RE = _re.compile(
    r"background(?:-color)?\s*:\s*(?:#(?:2563EB|3B82F6|1D4ED8|10B981|059669|EF4444|DC2626|0D9488|0F766E|6366F1|4F46E5|F59E0B|D97706|A855F7)|linear-gradient)",
    _re.IGNORECASE,
)


def _transform_qss_block(selector: str, body: str) -> str:
    sel_low = (selector or "").lower()
    keep_white_text = bool(_ACCENT_BG_RE.search(body)) or ("nav-btn-active" in sel_low)
    out = _re.sub(
        r"rgba\(\s*255\s*,\s*255\s*,\s*255\s*,\s*([0-9.]+)\s*\)",
        r"rgba(15, 23, 42, \1)",
        body,
    )

    def _repl_decl(match):
        prop = match.group(1).strip()
        val = match.group(2)
        is_text_prop = prop.lower() in ("color", "selection-color")

        def _repl_hex(hm):
            hx = hm.group(0).upper()
            if is_text_prop:
                if keep_white_text and hx in ("#FFFFFF", "#F8FAFC", "#F1F5F9"):
                    return hm.group(0)
                return _DARK_TO_LIGHT_TEXT.get(hx, _DARK_TO_LIGHT_SURFACE.get(hx, hm.group(0)))
            if hx == "#FFFFFF":
                return hm.group(0)
            return _DARK_TO_LIGHT_SURFACE.get(hx, hm.group(0))

        new_val = _re.sub(r"#[0-9A-Fa-f]{6}\b", _repl_hex, val)
        return f"{prop}: {new_val}"

    return _re.sub(r"([a-zA-Z-]+)\s*:\s*([^;{}]+)", _repl_decl, out)


def convert_qss_to_light(qss: str) -> str:
    if not qss:
        return qss
    if "{" not in qss:
        return _transform_qss_block("", qss)

    def _repl_rule(m):
        return f"{m.group(1)}{{{_transform_qss_block(m.group(1), m.group(2))}}}"

    return _re.sub(r"([^{}]+)\{([^{}]*)\}", _repl_rule, qss)


def get_current_theme() -> str:
    return _CURRENT_THEME


def set_current_theme(mode: str):
    global _CURRENT_THEME
    _CURRENT_THEME = "light" if str(mode).lower() == "light" else "dark"


def get_theme_style(mode: str = None) -> str:
    m = (mode or _CURRENT_THEME).lower()
    return convert_qss_to_light(THEME_STYLE) if m == "light" else THEME_STYLE


def apply_app_palette(app, mode: str = None):
    if app is None:
        return
    m = (mode or _CURRENT_THEME).lower()
    try:
        pal = _QPalette()
        if m == "light":
            pal.setColor(_QPalette.Window, QColor("#F8FAFC"))
            pal.setColor(_QPalette.WindowText, QColor("#0F172A"))
            pal.setColor(_QPalette.Base, QColor("#FFFFFF"))
            pal.setColor(_QPalette.AlternateBase, QColor("#F1F5F9"))
            pal.setColor(_QPalette.Text, QColor("#0F172A"))
            pal.setColor(_QPalette.Button, QColor("#E2E8F0"))
            pal.setColor(_QPalette.ButtonText, QColor("#0F172A"))
            pal.setColor(_QPalette.Highlight, QColor("#2563EB"))
            pal.setColor(_QPalette.HighlightedText, QColor("#FFFFFF"))
        else:
            pal.setColor(_QPalette.Window, QColor("#171717"))
            pal.setColor(_QPalette.WindowText, QColor("#F1F5F9"))
            pal.setColor(_QPalette.Base, QColor("#1E2028"))
            pal.setColor(_QPalette.AlternateBase, QColor("#252834"))
            pal.setColor(_QPalette.Text, QColor("#F1F5F9"))
            pal.setColor(_QPalette.Button, QColor("#242731"))
            pal.setColor(_QPalette.ButtonText, QColor("#F1F5F9"))
            pal.setColor(_QPalette.Highlight, QColor("#2563EB"))
            pal.setColor(_QPalette.HighlightedText, QColor("#FFFFFF"))
        app.setPalette(pal)
    except Exception:
        pass


def apply_theme_to_widget(root_widget, mode: str = None):
    if root_widget is None:
        return
    m = (mode or _CURRENT_THEME).lower()
    targets = [root_widget] + list(root_widget.findChildren(_QWidget))
    for w in targets:
        try:
            cur_ss = w.styleSheet()
            orig_dark = w.property("_booking_dark_qss")
            if orig_dark is None:
                if not cur_ss:
                    continue
                w.setProperty("_booking_dark_qss", cur_ss)
                orig_dark = cur_ss
            new_ss = convert_qss_to_light(orig_dark) if m == "light" else orig_dark
            if new_ss != cur_ss:
                w.setStyleSheet(new_ss)
        except Exception:
            pass
    try:
        root_widget.update()
    except Exception:
        pass


class _ThemeDialogFilter(_QObject):
    def eventFilter(self, obj, event):
        if event.type() == _QEvent.Show and isinstance(obj, _QDialog):
            if _CURRENT_THEME == "light":
                apply_theme_to_widget(obj, "light")
        return super().eventFilter(obj, event)


def install_theme_dialog_filter(app):
    global _THEME_FILTER_INSTANCE
    if app is None or _THEME_FILTER_INSTANCE is not None:
        return
    _THEME_FILTER_INSTANCE = _ThemeDialogFilter(app)
    app.installEventFilter(_THEME_FILTER_INSTANCE)

