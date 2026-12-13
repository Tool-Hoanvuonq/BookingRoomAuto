# -*- coding: utf-8 -*-
"""
ui_qt.main_window - BookingRoomAuto PyQt5 Main Window
Cloned 100% from Yuno OrderFast Pro PyQt5 UI design system,
wired directly to BookingRoomAuto Vinpearl & CloudHMS backend services.
"""

import csv
import json
import os
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QTableWidget, QTableWidgetItem,
    QHeaderView, QCheckBox, QMenu, QAbstractItemView, QStackedWidget, QFrame,
    QFileDialog, QDoubleSpinBox, QFormLayout, QInputDialog, QTabWidget, QComboBox, QMessageBox
)
from PyQt5.QtCore import Qt, QSize, QPropertyAnimation, QEasingCurve, QTimer, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QCursor, QIcon

from core.config import settings
from core.net_clock import net_clock
from core.settings_manager import SettingsManager
from core.account_manager import AccountManager
from core.device_manager import DeviceManager
from core.history_manager import HistoryManager
from core.alert_service import alert_service
from api.client import HttpClient
from api.auth_service import AuthService
from api.owner_service import VillaOwnerService
from api.search_service import SearchService
from api.booking_service import BookingService
from api.constants import BRIDGE_SERVER_URL
from engine.worker import BookingWorker
from engine.hunter import HunterEngine
from engine.template_manager import BookingTemplateManager
from models.hotel import HotelItem, RoomCandidate
from models.booking import BookerProfile, BookingResult

from ui_qt.theme import (
    THEME_STYLE, APP_NAME, APP_SUBTITLE, APP_VERSION, BOOKING_COLUMNS,
    NoWheelComboBox, NoWheelSpinBox, AnimatedToggle, get_current_theme, set_current_theme,
    get_theme_style, apply_theme_to_widget, apply_app_palette, install_theme_dialog_filter
)
from ui_qt.icons import SIDEBAR_SVGS, MENU_SVGS, render_svg_icon, get_hotel_icon, ensure_combo_arrow_icons
from ui_qt.dialogs import (
    BookingTaskDialog, AccountDialog, ColumnVisibilityDialog, ManualOtpDialog,
    show_modern_alert, show_modern_confirm
)
from ui_qt.dashboard_view import MissionControlDashboard


class SlidingStackedWidget(QStackedWidget):
    def slide_in_index(self, next_index: int):
        if next_index != self.currentIndex():
            self.setCurrentIndex(next_index)


class AnimatedTopNavBar(QWidget):
    """Thanh điều hướng top tabs với animation trượt pill xanh mượt mà (giống Yuno OrderFast Pro)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("top_nav_bar")
        self.h_nav = QHBoxLayout(self)
        self.h_nav.setContentsMargins(14, 6, 14, 6)
        self.h_nav.setSpacing(10)

        self.indicator = QFrame(self)
        self.indicator.setObjectName("nav_indicator")
        self.indicator.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.indicator.lower()

        self.buttons = []
        self.current_index = 0
        self.anim = None

    def add_tab_button(self, btn: QPushButton, index: int):
        self.h_nav.addWidget(btn)
        self.buttons.append((btn, index))

    def finish_tabs(self):
        self.h_nav.addStretch()

        self.btn_check_update = QPushButton("🚀 Cập nhật")
        self.btn_check_update.setObjectName("btn_nav_update")
        self.btn_check_update.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_check_update.setToolTip(f"Kiểm tra & cập nhật phần mềm tự động (hiện tại v{APP_VERSION})")
        self.btn_check_update.setStyleSheet("""
            QPushButton#btn_nav_update {
                background: rgba(37, 99, 235, 0.16);
                border: 1px solid rgba(59, 130, 246, 0.45);
                color: #60A5FA;
                font-weight: 600;
                font-size: 12px;
                padding: 5px 14px;
                border-radius: 7px;
            }
            QPushButton#btn_nav_update:hover {
                background: #2563EB;
                border-color: #60A5FA;
                color: #FFFFFF;
            }
        """)
        self.h_nav.addWidget(self.btn_check_update)

    def sync_indicator_instant(self):
        if not self.buttons or self.current_index >= len(self.buttons):
            return
        geom = self.buttons[self.current_index][0].geometry()
        if geom.width() > 0:
            self.indicator.setGeometry(geom)
            self.indicator.show()
            self.indicator.lower()

    def slide_to_index(self, target_index: int):
        if target_index >= len(self.buttons):
            return
        target_btn = self.buttons[target_index][0]
        start_geom = self.indicator.geometry()
        end_geom = target_btn.geometry()
        self.current_index = target_index

        if not self.isVisible() or start_geom.width() == 0 or end_geom.width() == 0:
            self.indicator.setGeometry(end_geom)
            return

        if self.anim and self.anim.state() == QPropertyAnimation.Running:
            self.anim.stop()
        self.anim = QPropertyAnimation(self.indicator, b"geometry")
        self.anim.setDuration(220)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.setStartValue(start_geom)
        self.anim.setEndValue(end_geom)
        self.anim.start()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.sync_indicator_instant()

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.sync_indicator_instant)


class BookingMainWindow(QMainWindow):
    """Cửa sổ chính BookingRoomAuto (PyQt5) — 100% layout Yuno OrderFast Pro."""

    sig_log = pyqtSignal(str, str)
    sig_hunter_stopped = pyqtSignal()
    sig_booking_result = pyqtSignal(bool, str, str)
    sig_room_found = pyqtSignal(str, str, str, int, int)
    sig_bridge_status = pyqtSignal(bool, str)
    sig_live_devices = pyqtSignal(list)
    sig_accounts_changed = pyqtSignal()
    sig_update_available = pyqtSignal(dict)
    sig_report_fetched = pyqtSignal(bool, list, str)
    sig_otp_manual_prompt = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        ensure_combo_arrow_icons()

        self.setWindowTitle(f"{APP_NAME} - {APP_SUBTITLE}")
        self.setMinimumSize(1120, 700)
        self._center_window()
        self.setStyleSheet(THEME_STYLE)

        # Icon ứng dụng
        logo_path = settings.BASE_DIR / "assets" / "yuno_logo_badge.png"
        if not logo_path.exists():
            logo_path = settings.BASE_DIR / "assets" / "hoanvuonq.png"
        if logo_path.exists():
            self.setWindowIcon(QIcon(str(logo_path)))
        self.apply_dark_title_bar(True)

        # Backend Services & Managers
        self.http_client = HttpClient()
        self.auth_service = AuthService(self.http_client)
        self.owner_service = VillaOwnerService(self.http_client)
        self.search_service = SearchService(self.http_client)
        self.booking_service = BookingService(self.http_client)

        self.account_manager = AccountManager()
        self.device_manager = DeviceManager()
        self.history_manager = HistoryManager()
        self.template_manager = BookingTemplateManager(
            booking_service=self.booking_service,
            owner_service=self.owner_service,
        )

        self.worker = BookingWorker(
            booking_service=self.booking_service,
            owner_service=self.owner_service,
            on_booking_success=self._cb_booking_success,
            on_booking_failed=self._cb_booking_failed,
            on_log=self._cb_log,
        )
        self.hunter = HunterEngine(
            search_service=self.search_service,
            worker=self.worker,
            on_log=self._cb_log,
            on_room_found=self._cb_room_found,
            on_finished=self._cb_hunter_stopped,
        )

        # State
        self.app_settings: Dict[str, Any] = SettingsManager.load_settings() or {}
        self.hotels: List[HotelItem] = self._load_hotels_data()
        self.tasks_file: Path = settings.DATA_DIR / "booking_tasks.json"
        self.tasks: List[Dict[str, Any]] = self._load_tasks()
        self.hidden_columns: List[str] = list(self.app_settings.get("hidden_columns", []))
        self.active_task_id: Optional[str] = None
        self.scheduled_timers: Dict[str, QTimer] = {}
        self.select_all_checked: bool = True
        self._bridge_is_online: bool = False
        self._seen_live_devices: Dict[str, tuple] = {}
        self._seen_live_extensions: Dict[str, tuple] = {}
        self._online_extensions: List[Dict[str, Any]] = []
        self._handled_otp_requests: set = set()
        self._seen_otp_msg_ids: set = set()
        self._active_imap_stops: Dict[str, threading.Event] = {}

        # Signals
        self.sig_log.connect(self._append_log_ui)
        self.sig_hunter_stopped.connect(self._on_hunter_stopped_ui)
        self.sig_booking_result.connect(self._on_booking_result_ui)
        self.sig_room_found.connect(self._on_room_found_ui)
        self.sig_bridge_status.connect(self._on_bridge_status_ui)
        self.sig_live_devices.connect(self._on_live_devices_synced)
        self.sig_accounts_changed.connect(self.refresh_accounts_table)
        self.sig_update_available.connect(self._on_update_available_ui)
        self.sig_report_fetched.connect(self._on_report_fetched_ui)
        self.sig_otp_manual_prompt.connect(self._show_manual_otp_dialog)

        # Build UI
        self.init_ui()
        self.refresh_tasks_table()
        self.refresh_hotels_table()
        self.refresh_accounts_table()
        self.refresh_devices_table()
        self.refresh_history_table()
        self.refresh_overview_dashboard()

        # Timers (Live clock + Bridge monitor)
        self.clock_timer = QTimer(self)
        self.clock_timer.timeout.connect(self._update_live_clock)
        self.clock_timer.start(1000)

        self.bridge_timer = QTimer(self)
        self.bridge_timer.timeout.connect(self._check_bridge_async)
        self.bridge_timer.start(3000)
        QTimer.singleShot(500, self._check_bridge_async)
        QTimer.singleShot(800, self._sync_netclock_async)
        QTimer.singleShot(1800, self._check_app_update_async)

        # Cố định giao diện Dark Mode chuẩn
        self.app_settings["ui_theme"] = "dark"

        # Load active token into HttpClient if available
        self._load_active_token_on_startup()

    def open_update_dialog(self, update_info: Optional[dict] = None):
        from ui_qt.update_dialog import UpdateDialog
        dlg = UpdateDialog(parent=self, update_info=update_info)
        dlg.exec_()

    def _check_app_update_async(self, manual: bool = False):
        if manual:
            self.open_update_dialog()
            return
        from core.updater import CheckUpdateThread
        self._startup_update_thread = CheckUpdateThread(parent=self)
        self._startup_update_thread.result_signal.connect(self._on_update_available_ui)
        self._startup_update_thread.start()

    def _on_update_available_ui(self, info: dict):
        has_update = bool(info.get("has_update") and (info.get("download_url") or info.get("windows_url")))
        latest = str(info.get("latest_version") or "").strip()
        if not has_update:
            return
        if hasattr(self, "top_nav_bar") and hasattr(self.top_nav_bar, "btn_check_update"):
            self.top_nav_bar.btn_check_update.setText(f"🚀 Có bản v{latest}")
        self._append_log_ui(f"🚀 Có phiên bản PC mới v{latest} (hiện tại v{APP_VERSION}).", "INFO")
        self.open_update_dialog(update_info=info)

    def _center_window(self):
        try:
            screen = QApplication.primaryScreen()
            avail = screen.availableGeometry() if screen else None
            if avail and avail.width() > 0:
                w = min(1540, max(1120, avail.width() - 40))
                h = min(900, max(700, avail.height() - 40))
                self.resize(w, h)
                self.move(
                    avail.x() + max(0, (avail.width() - w) // 2),
                    avail.y() + max(0, (avail.height() - h) // 2),
                )
                return
        except Exception:
            pass
        self.resize(1520, 880)

    def apply_dark_title_bar(self, dark: bool = True):
        try:
            import ctypes
            hwnd = int(self.winId())
            val = ctypes.c_int(1 if dark else 0)
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
            if res != 0:
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, ctypes.byref(val), ctypes.sizeof(val))
        except Exception:
            pass

    # =========================================================================
    # THREAD-SAFE CALLBACKS
    # =========================================================================
    def _cb_log(self, msg: str, level: str = "INFO"):
        try:
            self.sig_log.emit(str(msg), str(level).upper())
        except RuntimeError:
            pass

    def _cb_hunter_stopped(self):
        try:
            self.sig_hunter_stopped.emit()
        except RuntimeError:
            pass

    def _cb_booking_success(self, result: BookingResult, candidate: RoomCandidate):
        code = result.reservation_number or "OK"
        stay_str = " -> ".join(candidate.stay_dates[:2]) if candidate.stay_dates else ""
        active_acc = self.account_manager.get_active_account()
        self.history_manager.add_record(
            hotel_name=candidate.hotel_name,
            hotel_code=candidate.property_code,
            reservation_number=code,
            is_success=True,
            status_code=result.status_code or "200",
            message=result.message or "Đặt phòng thành công",
            stay_dates=stay_str,
            account_used=active_acc.username if active_acc else "",
        )
        self.sig_booking_result.emit(True, code, f"{candidate.hotel_name} — {candidate.room_type_name} ({code})")

    def _cb_booking_failed(self, result: BookingResult, candidate: RoomCandidate):
        self.sig_booking_result.emit(False, result.status_code or "ERR", result.message or "Đặt phòng thất bại")

    def _cb_room_found(self, candidate: RoomCandidate):
        active_task = next((t for t in self.tasks if t["id"] == self.active_task_id), None)
        ci = active_task.get("checkin_date", "") if active_task else ""
        co = active_task.get("checkout_date", "") if active_task else ""
        acc_name = active_task.get("account_username", "") if active_task else ""
        pts = int(candidate.points_required or self.app_settings.get("points_per_room_night", 20))
        alert_service.notify_room_found(
            hotel_name=candidate.hotel_name,
            room_type=candidate.room_type_name,
            rate_plan=candidate.rate_plan_code,
            available_qty=int(candidate.available_quantity or 1),
            points_required=pts,
            checkin=ci,
            checkout=co,
            account_name=acc_name,
        )
        self.sig_room_found.emit(
            candidate.hotel_name,
            candidate.room_type_name,
            candidate.rate_plan_code,
            int(candidate.available_quantity or 1),
            pts,
        )

    # =========================================================================
    # THEME ENGINE
    # =========================================================================
    def toggle_theme(self):
        next_mode = "light" if get_current_theme() == "dark" else "dark"
        self.apply_theme(next_mode, save=True)

    def apply_theme(self, mode: str, save: bool = True):
        m = "light" if str(mode).lower() == "light" else "dark"
        set_current_theme(m)
        app = QApplication.instance()
        if app is not None:
            install_theme_dialog_filter(app)
            apply_app_palette(app, m)

        self.setProperty("_booking_dark_qss", THEME_STYLE)
        apply_theme_to_widget(self, m)
        self.setStyleSheet(get_theme_style(m))
        self.apply_dark_title_bar(dark=(m == "dark"))

        if hasattr(self.top_nav_bar, "btn_theme_toggle"):
            self.top_nav_bar.btn_theme_toggle.setText("🌙 Tối" if m == "light" else "☀️ Sáng")

        inactive_col = "#475569" if m == "light" else "#94A3B8"
        cur_idx = self.main_stack.currentIndex() if hasattr(self, "main_stack") else 0
        for btn, icon_key, target_screen in getattr(self, "nav_buttons", []):
            col = "#FFFFFF" if target_screen == cur_idx else inactive_col
            btn.setIcon(render_svg_icon(SIDEBAR_SVGS[icon_key], col, 16))

        if save:
            self.app_settings["ui_theme"] = m
            SettingsManager.save_settings(self.app_settings)

    # =========================================================================
    # UI CONSTRUCTION
    # =========================================================================
    def _create_terminal_dots(self) -> QWidget:
        w = QWidget()
        w.setStyleSheet("background: transparent; border: none;")
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 8, 0)
        h.setSpacing(6)
        for color, border in [("#FF5F56", "#E0443E"), ("#FFBD2E", "#DEA123"), ("#27C93F", "#1AAB29")]:
            dot = QFrame()
            dot.setFixedSize(11, 11)
            dot.setStyleSheet(f"QFrame {{ background-color: {color}; border: 1px solid {border}; border-radius: 5px; }}")
            h.addWidget(dot)
        return w

    def _create_stat_card(self, title: str, value: str, color_hex: str) -> QWidget:
        card = QWidget()
        card.setObjectName("status_card")
        v = QVBoxLayout(card)
        v.setContentsMargins(14, 8, 14, 8)
        v.setSpacing(3)
        lbl_t = QLabel(title)
        lbl_t.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: 600;")
        lbl_v = QLabel(value)
        lbl_v.setObjectName("stat_val")
        lbl_v.setStyleSheet(f"color: {color_hex}; font-size: 16px; font-weight: bold;")
        v.addWidget(lbl_t)
        v.addWidget(lbl_v)
        return card

    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        v_frame = QVBoxLayout(central)
        v_frame.setContentsMargins(0, 0, 0, 0)
        v_frame.setSpacing(0)

        # 1. TOP NAVIGATION BAR
        self.top_nav_bar = AnimatedTopNavBar(self)
        self.nav_buttons = []

        nav_items = [
            ("tools", "Tổng quan", 0),
            ("order", "Đặt phòng", 1),
            ("hotel", "Khách sạn", 2),
            ("account", "Tài khoản", 3),
            ("device", "Thiết bị && Bridge", 4),
            ("report", "Báo Cáo", 5),
            ("settings", "Cài đặt", 6),
        ]
        for icon_key, text, target_screen in nav_items:
            btn = QPushButton(f" {text}")
            btn.setCursor(QCursor(Qt.PointingHandCursor))
            btn.setIconSize(QSize(16, 16))
            if target_screen == 0:
                btn.setProperty("class", "nav-btn-active")
                btn.setIcon(render_svg_icon(SIDEBAR_SVGS[icon_key], "#FFFFFF", 16))
            else:
                btn.setProperty("class", "nav-btn")
                btn.setIcon(render_svg_icon(SIDEBAR_SVGS[icon_key], "#94A3B8", 16))
            btn.clicked.connect(lambda checked, s=target_screen: self.switch_screen(s))
            self.top_nav_bar.add_tab_button(btn, target_screen)
            self.nav_buttons.append((btn, icon_key, target_screen))

        self.top_nav_bar.finish_tabs()
        self.top_nav_bar.btn_check_update.clicked.connect(lambda: self.open_update_dialog())
        v_frame.addWidget(self.top_nav_bar)

        # 2. MAIN STACKED SCREENS
        self.main_stack = SlidingStackedWidget()
        self.screen_overview = MissionControlDashboard(
            on_open_device=self._jump_to_device,
            on_open_tasks=lambda: self.switch_screen(1),
            on_dispatch_devices=self._on_dashboard_real_dispatch,
            on_scan_devices=self.scan_adb_devices,
            on_stop_devices=self._send_stop_hunt_to_all_devices,
            parent=self,
        )
        self.main_stack.addWidget(self.screen_overview)            # 0: Tổng quan (Mission Control)
        self.main_stack.addWidget(self.build_booking_screen())     # 1: Đặt phòng
        self.main_stack.addWidget(self.build_hotels_screen())      # 2: Khách sạn
        self.main_stack.addWidget(self.build_accounts_screen())    # 3: Tài khoản
        self.main_stack.addWidget(self.build_devices_screen())     # 4: Thiết bị & Bridge
        self.main_stack.addWidget(self.build_history_screen())     # 5: Báo Cáo
        self.main_stack.addWidget(self.build_settings_screen())    # 6: Cài đặt
        v_frame.addWidget(self.main_stack, 1)

        # 3. GLOBAL BOTTOM STATUS BAR
        bottom_bar = QWidget()
        bottom_bar.setObjectName("bottom_bar")
        h_bot = QHBoxLayout(bottom_bar)
        h_bot.setContentsMargins(14, 6, 14, 6)
        h_bot.setSpacing(10)

        self.lbl_status_pill = QLabel("🟢 Sẵn sàng hoạt động")
        self.lbl_status_pill.setStyleSheet(
            "background-color: #064E3B; border: 1px solid #059669; color: #34D399; "
            "font-weight: bold; font-size: 11px; border-radius: 10px; padding: 2px 10px;"
        )
        h_bot.addWidget(self.lbl_status_pill)

        h_bot.addWidget(self._make_sep())
        self.lbl_server_sync = QLabel("🕒 Giờ Server (VN): Đang đồng bộ...")
        self.lbl_server_sync.setStyleSheet("color: #94A3B8; font-size: 11px;")
        h_bot.addWidget(self.lbl_server_sync)

        h_bot.addWidget(self._make_sep())
        self.lbl_bridge = QLabel("🔌 Bridge: Đang kiểm tra...")
        self.lbl_bridge.setStyleSheet("color: #94A3B8; font-size: 11px;")
        h_bot.addWidget(self.lbl_bridge)

        btn_bridge_chk = QPushButton("⚡ Kiểm tra Bridge")
        btn_bridge_chk.setProperty("class", "top-btn")
        btn_bridge_chk.setCursor(QCursor(Qt.PointingHandCursor))
        btn_bridge_chk.setFixedHeight(22)
        btn_bridge_chk.setStyleSheet("padding: 1px 8px; font-size: 11px; border-radius: 4px;")
        btn_bridge_chk.clicked.connect(self._check_bridge_async)
        h_bot.addWidget(btn_bridge_chk)

        h_bot.addWidget(self._make_sep())
        self.lbl_stats = QLabel("Tổng: 0 tác vụ   |   Đang chọn: 0   |   Thành công: 0   |   Thất bại: 0")
        self.lbl_stats.setStyleSheet("color: #94A3B8; font-size: 11px;")
        h_bot.addWidget(self.lbl_stats)

        h_bot.addStretch()
        lbl_ver = QLabel(f"v{APP_VERSION} · PyQt5")
        lbl_ver.setStyleSheet("color: #64748B; font-size: 11px;")
        h_bot.addWidget(lbl_ver)

        v_frame.addWidget(bottom_bar)

    def _make_sep(self) -> QLabel:
        sep = QLabel("|")
        sep.setStyleSheet("color: #334155;")
        return sep

    def _configure_table(self, tbl: QTableWidget, row_height: int = 42):
        """Chuẩn hóa toàn bộ bảng: không vỡ dòng, tự elide dấu ... và căn đều cột."""
        tbl.verticalHeader().setVisible(False)
        tbl.verticalHeader().setDefaultSectionSize(row_height)
        tbl.setWordWrap(False)
        tbl.setTextElideMode(Qt.ElideRight)
        tbl.setSelectionBehavior(QAbstractItemView.SelectRows)
        tbl.setEditTriggers(QAbstractItemView.NoEditTriggers)
        hh = tbl.horizontalHeader()
        hh.setStretchLastSection(False)
        hh.setMinimumSectionSize(40)
        hh.setDefaultAlignment(Qt.AlignCenter)

    def _mk_item(
        self,
        text: Any,
        align: int = Qt.AlignLeft | Qt.AlignVCenter,
        color: Optional[str] = None,
        bold: bool = False,
    ) -> QTableWidgetItem:
        s = "" if text is None else str(text)
        it = QTableWidgetItem(s)
        it.setTextAlignment(align)
        it.setToolTip(s)
        if color:
            it.setForeground(QColor(color))
        if bold:
            f = it.font()
            f.setBold(True)
            it.setFont(f)
        return it

    def switch_screen(self, index: int):
        self.main_stack.slide_in_index(index)
        self.top_nav_bar.slide_to_index(index)
        inactive_col = "#475569" if get_current_theme() == "light" else "#94A3B8"
        for btn, icon_key, target_screen in self.nav_buttons:
            is_active = (target_screen == index)
            btn.setProperty("class", "nav-btn-active" if is_active else "nav-btn")
            btn.style().unpolish(btn)
            btn.style().polish(btn)
            btn.setIcon(render_svg_icon(SIDEBAR_SVGS[icon_key], "#FFFFFF" if is_active else inactive_col, 16))
        if index == 0:
            self.refresh_overview_dashboard()
        elif index == 5:
            self.refresh_history_table()

    def _jump_to_device(self, device_id: str):
        self.switch_screen(4)
        for row, d in enumerate(self.device_manager.devices):
            if d.device_id == device_id:
                self.tbl_devices.selectRow(row)
                self._on_device_row_selected()
                break

    def refresh_overview_dashboard(self):
        if not hasattr(self, "screen_overview"):
            return
        tg_linked = bool(
            str(self.app_settings.get("telegram_bot_token", "")).strip()
            and str(self.app_settings.get("telegram_chat_id", "")).strip()
        )
        self.screen_overview.refresh_dashboard(
            devices=self.device_manager.devices,
            tasks=self.tasks,
            accounts=self.account_manager.accounts,
            bridge_online=self._bridge_is_online,
            bridge_url=self._get_lan_bridge_url(),
            is_hunting=self.hunter.is_running,
            telegram_linked=tg_linked,
        )

    # =========================================================================
    # SCREEN 0: ĐẶT PHÒNG (ACTION TOOLBAR + TASK TABLE + MACOS LOG CONSOLE)
    # =========================================================================
    def build_booking_screen(self) -> QWidget:
        screen = QWidget()
        v_main = QVBoxLayout(screen)
        v_main.setContentsMargins(18, 14, 18, 14)
        v_main.setSpacing(12)

        # Action Toolbar
        tb = QHBoxLayout()
        tb.setSpacing(8)

        btn_add = QPushButton(" Thêm tác vụ")
        btn_add.setProperty("class", "btn-green")
        btn_add.setCursor(QCursor(Qt.PointingHandCursor))
        btn_add.setIcon(render_svg_icon(MENU_SVGS["plus"], "#FFFFFF", 14))
        btn_add.setIconSize(QSize(14, 14))
        btn_add.clicked.connect(self.add_task)
        tb.addWidget(btn_add)

        tb.addSpacing(4)

        btn_run_now = QPushButton(" Chạy ngay")
        btn_run_now.setProperty("class", "btn-blue")
        btn_run_now.setCursor(QCursor(Qt.PointingHandCursor))
        btn_run_now.setIcon(render_svg_icon(MENU_SVGS["play"], "#FFFFFF", 14))
        btn_run_now.setIconSize(QSize(14, 14))
        btn_run_now.clicked.connect(lambda: self.start_selected_tasks(force_immediate=True))
        tb.addWidget(btn_run_now)

        btn_run_sched = QPushButton(" Chạy theo lịch")
        btn_run_sched.setProperty("class", "btn-teal")
        btn_run_sched.setCursor(QCursor(Qt.PointingHandCursor))
        btn_run_sched.setIcon(render_svg_icon(MENU_SVGS["calendar"], "#FFFFFF", 14))
        btn_run_sched.setIconSize(QSize(14, 14))
        btn_run_sched.clicked.connect(lambda: self.start_selected_tasks(force_immediate=False))
        tb.addWidget(btn_run_sched)

        btn_stop = QPushButton(" Dừng")
        btn_stop.setProperty("class", "btn-red")
        btn_stop.setCursor(QCursor(Qt.PointingHandCursor))
        btn_stop.setIcon(render_svg_icon(MENU_SVGS["stop"], "#FFFFFF", 14))
        btn_stop.setIconSize(QSize(14, 14))
        btn_stop.clicked.connect(self.stop_all_hunting)
        tb.addWidget(btn_stop)

        tb.addSpacing(6)

        btn_check = QPushButton(" Kiểm tra Token")
        btn_check.setProperty("class", "btn-purple")
        btn_check.setCursor(QCursor(Qt.PointingHandCursor))
        btn_check.setIcon(render_svg_icon(MENU_SVGS["shield_check"], "#FFFFFF", 14))
        btn_check.setIconSize(QSize(14, 14))
        btn_check.clicked.connect(self.check_readiness)
        tb.addWidget(btn_check)

        tb.addSpacing(6)

        btn_cols = QPushButton(" Cột hiển thị")
        btn_cols.setProperty("class", "btn-dark")
        btn_cols.setCursor(QCursor(Qt.PointingHandCursor))
        btn_cols.setIcon(render_svg_icon(MENU_SVGS["columns"], "#E2E8F0", 14))
        btn_cols.setIconSize(QSize(14, 14))
        btn_cols.clicked.connect(self.open_column_visibility_dialog)
        tb.addWidget(btn_cols)

        btn_csv = QPushButton(" Xuất CSV")
        btn_csv.setProperty("class", "btn-dark")
        btn_csv.setCursor(QCursor(Qt.PointingHandCursor))
        btn_csv.setIcon(render_svg_icon(MENU_SVGS["download"], "#E2E8F0", 14))
        btn_csv.setIconSize(QSize(14, 14))
        btn_csv.clicked.connect(self.export_tasks_csv)
        tb.addWidget(btn_csv)

        btn_refresh = QPushButton(" Làm mới")
        btn_refresh.setProperty("class", "btn-dark")
        btn_refresh.setCursor(QCursor(Qt.PointingHandCursor))
        btn_refresh.setIcon(render_svg_icon(MENU_SVGS["refresh"], "#E2E8F0", 14))
        btn_refresh.setIconSize(QSize(14, 14))
        btn_refresh.clicked.connect(self.refresh_tasks_table)
        tb.addWidget(btn_refresh)

        tb.addStretch()

        # Live Clock Pill (Orange gradient)
        clock_pill = QFrame()
        clock_pill.setObjectName("live_clock_pill")
        clock_pill.setFixedHeight(32)
        clock_pill.setStyleSheet("""
            #live_clock_pill {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(245, 158, 11, 0.24), stop:1 rgba(234, 88, 12, 0.16));
                border: 1px solid rgba(251, 146, 60, 0.55);
                border-radius: 8px;
            }
        """)
        h_clk = QHBoxLayout(clock_pill)
        h_clk.setContentsMargins(10, 0, 12, 0)
        h_clk.setSpacing(7)

        lbl_clk_ico = QLabel()
        lbl_clk_ico.setPixmap(render_svg_icon(SIDEBAR_SVGS["clock"], "#FB923C", 15).pixmap(15, 15))
        lbl_clk_ico.setStyleSheet("background: transparent; border: none;")
        h_clk.addWidget(lbl_clk_ico)

        self.lbl_live_clock = QLabel()
        self.lbl_live_clock.setStyleSheet("color: #FDE68A; font-size: 12.5px; font-weight: 700; background: transparent; border: none;")
        h_clk.addWidget(self.lbl_live_clock)
        self._update_live_clock()
        tb.addWidget(clock_pill)

        v_main.addLayout(tb)

        # Main Booking Tasks Table
        self.table = QTableWidget()
        self.table.setColumnCount(len(BOOKING_COLUMNS))
        self.table.setHorizontalHeaderLabels([c[0] for c in BOOKING_COLUMNS])
        self._configure_table(self.table, row_height=46)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.doubleClicked.connect(self.edit_selected_task)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.open_task_context_menu)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        for i, (_, width) in enumerate(BOOKING_COLUMNS):
            header.resizeSection(i, width)
        header.setSectionResizeMode(6, QHeaderView.Stretch)  # Khách sạn stretch
        header.sectionClicked.connect(self._on_table_header_clicked)

        v_main.addWidget(self.table, 5)

        # Console Log Panel (macOS 3-dots)
        console_box = QWidget()
        console_box.setObjectName("console_container")
        v_cons = QVBoxLayout(console_box)
        v_cons.setContentsMargins(0, 0, 0, 0)
        v_cons.setSpacing(0)

        cons_hdr = QWidget()
        cons_hdr.setObjectName("console_header")
        h_ch = QHBoxLayout(cons_hdr)
        h_ch.setContentsMargins(12, 7, 12, 7)
        h_ch.setSpacing(8)

        h_ch.addWidget(self._create_terminal_dots())
        lbl_log = QLabel("Nhật ký hoạt động (Live Real-time Worker Log)")
        lbl_log.setFont(QFont("Segoe UI", 11, QFont.Bold))
        lbl_log.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
        h_ch.addWidget(lbl_log)
        h_ch.addStretch()

        self.chk_dev_log = QCheckBox("🛠️ Log Dev")
        self.chk_dev_log.setChecked(False)
        self.chk_dev_log.setStyleSheet("color: #94A3B8; font-size: 12px; background: transparent;")
        h_ch.addWidget(self.chk_dev_log)

        self.chk_autoscroll = QCheckBox("Tự động cuộn")
        self.chk_autoscroll.setChecked(True)
        self.chk_autoscroll.setStyleSheet("color: #94A3B8; font-size: 12px; background: transparent;")
        h_ch.addWidget(self.chk_autoscroll)

        btn_clear_log = QPushButton("🗑️ Xóa log")
        btn_clear_log.setProperty("class", "top-btn")
        btn_clear_log.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clear_log.clicked.connect(lambda: self.txt_console.clear())
        h_ch.addWidget(btn_clear_log)
        v_cons.addWidget(cons_hdr)

        self.txt_console = QTextEdit()
        self.txt_console.setObjectName("txt_console")
        self.txt_console.setReadOnly(True)
        v_cons.addWidget(self.txt_console)

        v_main.addWidget(console_box, 3)
        return screen

    # =========================================================================
    # SCREEN 1: KHÁCH SẠN
    # =========================================================================
    def build_hotels_screen(self) -> QWidget:
        screen = QWidget()
        v = QVBoxLayout(screen)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(12)

        h_top = QHBoxLayout()
        lbl = QLabel("🏨  DANH SÁCH KHÁCH SẠN VINPEARL & CLOUDHMS")
        lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        h_top.addWidget(lbl)
        h_top.addStretch()

        self.ed_hotel_search = QLineEdit()
        self.ed_hotel_search.setPlaceholderText("Tìm theo tên, mã hoặc khu vực...")
        self.ed_hotel_search.setFixedWidth(280)
        self.ed_hotel_search.textChanged.connect(self.refresh_hotels_table)
        h_top.addWidget(self.ed_hotel_search)

        btn_load_json = QPushButton("📂 Nạp file JSON")
        btn_load_json.setProperty("class", "btn-dark")
        btn_load_json.setCursor(QCursor(Qt.PointingHandCursor))
        btn_load_json.clicked.connect(self.import_hotels_json)
        h_top.addWidget(btn_load_json)

        btn_quick_task = QPushButton("➕ Tạo tác vụ từ KS đã chọn")
        btn_quick_task.setProperty("class", "btn-green")
        btn_quick_task.setCursor(QCursor(Qt.PointingHandCursor))
        btn_quick_task.clicked.connect(self.create_task_from_selected_hotels)
        h_top.addWidget(btn_quick_task)
        v.addLayout(h_top)

        self.tbl_hotels = QTableWidget()
        self.tbl_hotels.setColumnCount(5)
        self.tbl_hotels.setHorizontalHeaderLabels(["✔", "Mã KS", "Tên Khách sạn", "Khu vực", "Hotel ID"])
        self._configure_table(self.tbl_hotels, row_height=42)
        self.tbl_hotels.setIconSize(QSize(20, 20))
        hh = self.tbl_hotels.horizontalHeader()
        hh.resizeSection(0, 44)
        hh.resizeSection(1, 110)
        hh.setSectionResizeMode(2, QHeaderView.Stretch)
        hh.resizeSection(3, 170)
        hh.resizeSection(4, 300)
        v.addWidget(self.tbl_hotels, 1)
        return screen

    # =========================================================================
    # SCREEN 2: TÀI KHOẢN VINPEARL
    # =========================================================================
    def build_accounts_screen(self) -> QWidget:
        screen = QWidget()
        v = QVBoxLayout(screen)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(12)

        h_top = QHBoxLayout()
        lbl = QLabel("👤  QUẢN LÝ ĐA TÀI KHOẢN VINPEARL & VILLA OWNER 2026")
        lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        h_top.addWidget(lbl)
        h_top.addStretch()

        btn_add = QPushButton(" Thêm tài khoản")
        btn_add.setProperty("class", "btn-green")
        btn_add.setCursor(QCursor(Qt.PointingHandCursor))
        btn_add.setIcon(render_svg_icon(MENU_SVGS["plus"], "#FFFFFF", 14))
        btn_add.clicked.connect(self.add_account_dialog)
        h_top.addWidget(btn_add)

        btn_import_txt = QPushButton(" 📥 Nhập TXT (|)")
        btn_import_txt.setProperty("class", "btn-dark")
        btn_import_txt.setCursor(QCursor(Qt.PointingHandCursor))
        btn_import_txt.setToolTip("Nhập hàng loạt từ file .txt: Email|Tên hiển thị hoặc Email|Tên hiển thị|Mật khẩu|SĐT|Ghi chú")
        btn_import_txt.clicked.connect(self.import_accounts_from_txt)
        h_top.addWidget(btn_import_txt)

        btn_test_imap = QPushButton(" Test App Pass (IMAP)")
        btn_test_imap.setProperty("class", "btn-blue")
        btn_test_imap.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_imap.setIcon(render_svg_icon(MENU_SVGS["zap"], "#FFFFFF", 14))
        btn_test_imap.setToolTip("Kiểm tra kết nối IMAP & App Password 16 ký tự của tài khoản đang chọn (hoặc toàn bộ tài khoản đã nhập App Pass)")
        btn_test_imap.clicked.connect(self.test_selected_account_imap)
        h_top.addWidget(btn_test_imap)
        v.addLayout(h_top)

        self.tbl_accounts = QTableWidget()
        self.tbl_accounts.setColumnCount(7)
        self.tbl_accounts.setHorizontalHeaderLabels([
            "Email / Tài khoản", "Tên hiển thị", "Người đặt (Booker)", "SĐT", "Email IMAP (OTP)", "Tình trạng App Pass", "Ghi chú"
        ])
        self._configure_table(self.tbl_accounts, row_height=42)
        self.tbl_accounts.doubleClicked.connect(self.edit_selected_account_dialog)
        self.tbl_accounts.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tbl_accounts.customContextMenuRequested.connect(self._show_accounts_context_menu)
        ah = self.tbl_accounts.horizontalHeader()
        ah.setSectionResizeMode(QHeaderView.Interactive)
        ah.resizeSection(0, 215)
        ah.resizeSection(1, 165)
        ah.resizeSection(2, 155)
        ah.resizeSection(3, 115)
        ah.resizeSection(4, 220)
        ah.resizeSection(5, 165)
        ah.setSectionResizeMode(6, QHeaderView.Stretch)
        v.addWidget(self.tbl_accounts, 1)
        return screen

    def _show_accounts_context_menu(self, pos):
        row = self.tbl_accounts.rowAt(pos.y())
        if row < 0 or row >= len(self.account_manager.accounts):
            return
        self.tbl_accounts.selectRow(row)
        acc = self.account_manager.accounts[row]

        menu = QMenu(self)
        act_imap = menu.addAction("⚡ Kiểm tra App Pass (IMAP)")
        menu.addSeparator()
        act_task = menu.addAction("📅 Tạo tác vụ đặt phòng cho tài khoản này")
        act_edit = menu.addAction("✏️ Sửa tài khoản / App Pass")
        menu.addSeparator()
        act_del = menu.addAction("🗑 Xóa tài khoản")

        chosen = menu.exec_(self.tbl_accounts.viewport().mapToGlobal(pos))
        if chosen == act_imap:
            self.test_selected_account_imap()
        elif chosen == act_edit:
            self.edit_selected_account_dialog()
        elif chosen == act_del:
            self.delete_selected_account()
        elif chosen == act_task:
            dlg = BookingTaskDialog(
                self.account_manager.accounts, self.hotels, self._default_booker_dict(),
                task_data={"account_username": acc.username},
                devices=self.device_manager.devices, parent=self,
            )
            if dlg.exec_() == dlg.Accepted:
                for data in dlg.get_tasks_list():
                    data["id"] = str(uuid.uuid4())[:8]
                    data["enabled"] = True
                    data["status"] = "Sẵn sàng"
                    data["result"] = "—"
                    self.tasks.append(data)
                self._save_tasks()
                self.refresh_tasks_table()
                self.switch_screen(1)
                self._append_log_ui(f"📅 Đã tạo tác vụ đặt phòng cho {acc.username}.", "SUCCESS")

    # =========================================================================
    # SCREEN 4: THIẾT BỊ & BRIDGE SERVER (1 MÁY = 1 APP = 1 TÁC VỤ)
    # =========================================================================
    def build_devices_screen(self) -> QWidget:
        screen = QWidget()
        v = QVBoxLayout(screen)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(12)

        h_top = QHBoxLayout()
        lbl = QLabel("📱  QUẢN LÝ ĐỘI THIẾT BỊ ANDROID — YBOOKING (1 MÁY = 1 LUỒNG)")
        lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        h_top.addWidget(lbl)
        h_top.addStretch()

        btn_scan = QPushButton("🔍 Quét Thiết bị")
        btn_scan.setProperty("class", "btn-blue")
        btn_scan.setCursor(QCursor(Qt.PointingHandCursor))
        btn_scan.clicked.connect(self.scan_adb_devices)
        h_top.addWidget(btn_scan)

        btn_rename = QPushButton("✏️ Đổi ID Máy")
        btn_rename.setProperty("class", "btn-purple")
        btn_rename.setCursor(QCursor(Qt.PointingHandCursor))
        btn_rename.clicked.connect(self.rename_selected_device)
        h_top.addWidget(btn_rename)

        btn_test_bridge = QPushButton("⚡ Ping Bridge")
        btn_test_bridge.setProperty("class", "btn-teal")
        btn_test_bridge.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_bridge.clicked.connect(self._check_bridge_async)
        h_top.addWidget(btn_test_bridge)
        v.addLayout(h_top)

        # 4 Thẻ thống kê đội máy
        h_cards = QHBoxLayout()
        h_cards.setSpacing(10)
        self.card_dev_total = self._create_stat_card("Tổng Thiết bị", "0 máy", "#38BDF8")
        self.card_dev_slots = self._create_stat_card("Tổng số App", "0 App", "#34D399")
        self.card_dev_screen = self._create_stat_card("Trạng thái Màn hình", "0 Mở khóa · 0 Khóa", "#FBBF24")
        bridge_title = "Server Relay (Cloud)" if BRIDGE_SERVER_URL.startswith("https://") else "Bridge Server (LAN Wi-Fi)"
        bridge_val = BRIDGE_SERVER_URL.replace("https://", "") if BRIDGE_SERVER_URL.startswith("https://") else self._get_lan_bridge_url()
        self.card_dev_bridge = self._create_stat_card(bridge_title, bridge_val, "#A78BFA")
        h_cards.addWidget(self.card_dev_total, 1)
        h_cards.addWidget(self.card_dev_slots, 1)
        h_cards.addWidget(self.card_dev_screen, 1)
        h_cards.addWidget(self.card_dev_bridge, 1)
        v.addLayout(h_cards)

        # Bảng Master: Danh sách thiết bị
        self.tbl_devices = QTableWidget()
        self.tbl_devices.setColumnCount(9)
        self.tbl_devices.setHorizontalHeaderLabels([
            "#", "ID Máy (Tự đặt)", "Tên thiết bị", "Ứng dụng (1 luồng)",
            "Màn hình", "Kết nối Server", "Pin", "Trợ năng", "Trạng thái"
        ])
        self._configure_table(self.tbl_devices, row_height=40)
        self.tbl_devices.itemSelectionChanged.connect(self._on_device_row_selected)
        self.tbl_devices.doubleClicked.connect(self.rename_selected_device)
        dh = self.tbl_devices.horizontalHeader()
        dh.setSectionResizeMode(QHeaderView.Interactive)
        dh.resizeSection(0, 44)
        dh.resizeSection(1, 130)
        dh.setSectionResizeMode(2, QHeaderView.Stretch)
        dh.resizeSection(3, 145)
        dh.resizeSection(4, 135)
        dh.resizeSection(5, 175)
        dh.resizeSection(6, 72)
        dh.resizeSection(7, 92)
        dh.resizeSection(8, 95)
        v.addWidget(self.tbl_devices, 3)

        # Header điều khiển thiết bị đang chọn (1 máy = 1 App = 1 tài khoản — bỏ bảng nhiều app nhân bản)
        action_bar = QFrame()
        action_bar.setProperty("class", "screen-card")
        h_sub = QHBoxLayout(action_bar)
        h_sub.setContentsMargins(14, 10, 14, 10)
        h_sub.setSpacing(10)

        self.lbl_slots_title = QLabel("🎯  Chọn 1 thiết bị ở bảng trên để điều khiển (1 máy = 1 App = 1 tài khoản)")
        self.lbl_slots_title.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.lbl_slots_title.setStyleSheet("color: #38BDF8;")
        h_sub.addWidget(self.lbl_slots_title, 1)

        self.chk_stop_at_payment = QCheckBox("🛡 Test an toàn (dừng trước Thanh toán)")
        self.chk_stop_at_payment.setChecked(False)
        self.chk_stop_at_payment.setStyleSheet("color: #FBBF24; font-weight: 600; padding-right: 6px;")
        self.chk_stop_at_payment.setToolTip("Bật khi test: app chạy đủ các bước nhưng DỪNG ngay trước nút Thanh toán, không tốn điểm.")
        h_sub.addWidget(self.chk_stop_at_payment)

        btn_test_otp = QPushButton("🔑 Test Bắn OTP")
        btn_test_otp.setProperty("class", "btn-blue")
        btn_test_otp.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_otp.setToolTip("Nhập 6 số để test bắn thẳng OTP xuống điện thoại đang chọn (đo tốc độ nhận OTP).")
        btn_test_otp.clicked.connect(self.test_send_otp_selected_device)
        h_sub.addWidget(btn_test_otp)

        btn_dispatch_slot = QPushButton("🚀 Gửi Lệnh && Chạy Đặt Ngay")
        btn_dispatch_slot.setProperty("class", "btn-green")
        btn_dispatch_slot.setCursor(QCursor(Qt.PointingHandCursor))
        btn_dispatch_slot.clicked.connect(self.dispatch_test_to_selected_slot)
        h_sub.addWidget(btn_dispatch_slot)
        v.addWidget(action_bar)
        return screen

    # =========================================================================
    # SCREEN 5: BÁO CÁO ĐẶT PHÒNG (API MYVINPEARL + LỊCH SỬ LOCAL)
    # =========================================================================
    def build_history_screen(self) -> QWidget:
        screen = QWidget()
        v = QVBoxLayout(screen)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(12)

        h_top = QHBoxLayout()
        lbl = QLabel("📊  BÁO CÁO PHÒNG ĐÃ ĐẶT (API MYVINPEARL & LỊCH SỬ)")
        lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        h_top.addWidget(lbl)
        h_top.addStretch()

        self.cmb_report_account = QComboBox()
        self.cmb_report_account.setMinimumWidth(220)
        self.cmb_report_account.setToolTip("Chọn tài khoản cần tra cứu đơn đặt phòng từ MyVinpearl API")
        h_top.addWidget(self.cmb_report_account)

        self.btn_fetch_api_report = QPushButton(" 🔄 Check Phòng Đã Đặt (API)")
        self.btn_fetch_api_report.setProperty("class", "btn-green")
        self.btn_fetch_api_report.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_fetch_api_report.clicked.connect(self.fetch_api_booking_report_async)
        h_top.addWidget(self.btn_fetch_api_report)

        btn_export_csv = QPushButton(" 📥 Xuất CSV")
        btn_export_csv.setProperty("class", "btn-blue")
        btn_export_csv.setCursor(QCursor(Qt.PointingHandCursor))
        btn_export_csv.clicked.connect(self.export_booking_report_csv)
        h_top.addWidget(btn_export_csv)

        btn_ref = QPushButton(" Làm mới")
        btn_ref.setProperty("class", "btn-dark")
        btn_ref.setCursor(QCursor(Qt.PointingHandCursor))
        btn_ref.setIcon(render_svg_icon(MENU_SVGS["refresh"], "#E2E8F0", 14))
        btn_ref.clicked.connect(self.refresh_history_table)
        h_top.addWidget(btn_ref)

        btn_clr = QPushButton(" Xóa lịch sử")
        btn_clr.setProperty("class", "btn-red")
        btn_clr.setCursor(QCursor(Qt.PointingHandCursor))
        btn_clr.setIcon(render_svg_icon(MENU_SVGS["trash"], "#FFFFFF", 14))
        btn_clr.clicked.connect(self.clear_history)
        h_top.addWidget(btn_clr)
        v.addLayout(h_top)

        self.lbl_report_summary = QLabel("Chọn tài khoản rồi bấm 'Check Phòng Đã Đặt (API)' để tra cứu đơn đã đặt trực tiếp từ MyVinpearl.")
        self.lbl_report_summary.setStyleSheet("color: #94A3B8; font-size: 12px;")
        v.addWidget(self.lbl_report_summary)

        self.report_tabs = QTabWidget()

        # Tab 1: Phòng đã đặt trực tiếp từ MyVinpearl API
        tab_api = QWidget()
        v_api = QVBoxLayout(tab_api)
        v_api.setContentsMargins(0, 8, 0, 0)
        self.tbl_api_report = QTableWidget()
        self.tbl_api_report.setColumnCount(9)
        self.tbl_api_report.setHorizontalHeaderLabels([
            "Mã Booking", "Khách sạn", "Hạng phòng", "Nhận → Trả",
            "Khách", "Điểm / Giá", "Trạng thái", "Tài khoản", "Ngày tạo"
        ])
        self._configure_table(self.tbl_api_report, row_height=40)
        ha = self.tbl_api_report.horizontalHeader()
        ha.setSectionResizeMode(QHeaderView.Interactive)
        ha.resizeSection(0, 130)
        ha.resizeSection(1, 240)
        ha.resizeSection(2, 200)
        ha.resizeSection(3, 175)
        ha.resizeSection(4, 150)
        ha.resizeSection(5, 105)
        ha.resizeSection(6, 115)
        ha.resizeSection(7, 175)
        ha.setSectionResizeMode(8, QHeaderView.Stretch)
        v_api.addWidget(self.tbl_api_report, 1)
        self.report_tabs.addTab(tab_api, "🏨 Phòng Đã Đặt (API MyVinpearl)")

        # Tab 2: Lịch sử đặt phòng local của Tool
        tab_local = QWidget()
        v_loc = QVBoxLayout(tab_local)
        v_loc.setContentsMargins(0, 8, 0, 0)
        self.tbl_history = QTableWidget()
        self.tbl_history.setColumnCount(7)
        self.tbl_history.setHorizontalHeaderLabels([
            "Thời gian", "Khách sạn", "Mã KS", "Tài khoản", "Mã Booking", "Trạng thái", "Chi tiết / Phản hồi"
        ])
        self._configure_table(self.tbl_history, row_height=40)
        hh = self.tbl_history.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.Interactive)
        hh.resizeSection(0, 155)
        hh.resizeSection(1, 260)
        hh.resizeSection(2, 85)
        hh.resizeSection(3, 195)
        hh.resizeSection(4, 130)
        hh.resizeSection(5, 115)
        hh.setSectionResizeMode(6, QHeaderView.Stretch)
        v_loc.addWidget(self.tbl_history, 1)
        self.report_tabs.addTab(tab_local, "📋 Lịch Sử Tool Local")

        v.addWidget(self.report_tabs, 1)
        self._api_report_rows: List[Dict[str, Any]] = []
        self._refresh_report_account_combo()
        return screen

    def _refresh_report_account_combo(self):
        if not hasattr(self, "cmb_report_account"):
            return
        cur = self.cmb_report_account.currentData()
        self.cmb_report_account.blockSignals(True)
        self.cmb_report_account.clear()
        self.cmb_report_account.addItem("Tài khoản đang hoạt động (Active)", "__ACTIVE__")
        self.cmb_report_account.addItem("Tất cả tài khoản đã lưu (Quét lần lượt)", "__ALL__")
        for acc in self.account_manager.accounts:
            pts = (acc.extra or {}).get("points")
            pts_lbl = f" ({pts}đ)" if pts is not None else ""
            self.cmb_report_account.addItem(f"{acc.username}{pts_lbl}", acc.username)
        idx = self.cmb_report_account.findData(cur)
        if idx >= 0:
            self.cmb_report_account.setCurrentIndex(idx)
        self.cmb_report_account.blockSignals(False)

    def fetch_api_booking_report_async(self):
        target = self.cmb_report_account.currentData() if hasattr(self, "cmb_report_account") else "__ACTIVE__"
        self.btn_fetch_api_report.setEnabled(False)
        self.btn_fetch_api_report.setText(" ⏳ Đang kiểm tra API...")
        self.lbl_report_summary.setText("Đang gọi MyVinpearl API lấy danh sách phòng đã đặt...")

        def _worker():
            try:
                from api.client import HttpClient
                from api.auth_service import AuthService
                from api.booking_service import BookingService

                targets = []
                if target == "__ALL__":
                    targets = list(self.account_manager.accounts)
                elif target == "__ACTIVE__":
                    act = self.account_manager.get_active_account()
                    if act:
                        targets = [act]
                else:
                    acc = next((a for a in self.account_manager.accounts if a.username == target), None)
                    if acc:
                        targets = [acc]

                if not targets:
                    ok, rows, msg = self.booking_service.fetch_my_booked_rooms(account_label="Active Session")
                    self.sig_report_fetched.emit(ok, rows, msg)
                    return

                all_rows: List[Dict[str, Any]] = []
                errs: List[str] = []
                for acc in targets:
                    cli = HttpClient()
                    if acc.access_token and acc.vin3s_token:
                        cli.set_tokens(acc.access_token, acc.vin3s_token)
                    elif acc.password:
                        auth = AuthService(cli)
                        login_res = auth.login(acc.username, acc.password)
                        if not login_res.get("success"):
                            errs.append(f"{acc.username}: {login_res.get('message', 'Đăng nhập thất bại')}")
                            continue
                        acc.access_token = cli.access_token or ""
                        acc.vin3s_token = cli.vin3s_token or ""
                        self.account_manager.save()
                    else:
                        errs.append(f"{acc.username}: chưa có token/mật khẩu")
                        continue

                    bs = BookingService(cli)
                    ok, rows, msg = bs.fetch_my_booked_rooms(account_label=acc.username)
                    if not ok and "401" in msg and acc.password:
                        auth = AuthService(cli)
                        login_res = auth.login(acc.username, acc.password)
                        if login_res.get("success"):
                            acc.access_token = cli.access_token or ""
                            acc.vin3s_token = cli.vin3s_token or ""
                            self.account_manager.save()
                            ok, rows, msg = bs.fetch_my_booked_rooms(account_label=acc.username)
                    if ok:
                        all_rows.extend(rows)
                    else:
                        errs.append(f"{acc.username}: {msg}")

                summary_msg = f"Đã tải {len(all_rows)} phòng đã đặt từ {len(targets)} tài khoản."
                if errs:
                    summary_msg += f" | Lỗi: {'; '.join(errs[:2])}"
                self.sig_report_fetched.emit(len(all_rows) > 0 or not errs, all_rows, summary_msg)
            except Exception as e:
                self.sig_report_fetched.emit(False, [], f"Lỗi tra cứu API: {e}")

        threading.Thread(target=_worker, daemon=True).start()

    def _on_report_fetched_ui(self, ok: bool, rows: list, msg: str):
        self.btn_fetch_api_report.setEnabled(True)
        self.btn_fetch_api_report.setText(" 🔄 Check Phòng Đã Đặt (API)")
        self._api_report_rows = list(rows or [])
        now_s = datetime.now().strftime("%H:%M:%S %d/%m/%Y")
        color = "#34D399" if ok else "#F87171"
        self.lbl_report_summary.setStyleSheet(f"color: {color}; font-size: 12px; font-weight: 600;")
        self.lbl_report_summary.setText(f"{msg} (Cập nhật lúc {now_s})")

        self.tbl_api_report.setRowCount(len(self._api_report_rows))
        for r_idx, row in enumerate(self._api_report_rows):
            self.tbl_api_report.setItem(r_idx, 0, self._mk_item(row.get("booking_code", "—"), Qt.AlignCenter, "#38BDF8", bold=True))
            self.tbl_api_report.setItem(r_idx, 1, self._mk_item(row.get("hotel_name", "—")))
            self.tbl_api_report.setItem(r_idx, 2, self._mk_item(row.get("room_name", "—")))
            self.tbl_api_report.setItem(r_idx, 3, self._mk_item(row.get("dates", "—"), Qt.AlignCenter, "#E2E8F0"))
            self.tbl_api_report.setItem(r_idx, 4, self._mk_item(row.get("guest_name", "—")))
            self.tbl_api_report.setItem(r_idx, 5, self._mk_item(row.get("price", "—"), Qt.AlignCenter, "#FBBF24", bold=True))
            st = str(row.get("status", "—")).upper()
            st_col = "#34D399" if any(k in st for k in ("CONFIRM", "SUCCESS", "BOOKED", "PAID", "COMPLETE")) else ("#F87171" if "CANCEL" in st or "FAIL" in st else "#FBBF24")
            self.tbl_api_report.setItem(r_idx, 6, self._mk_item(st, Qt.AlignCenter, st_col, bold=True))
            self.tbl_api_report.setItem(r_idx, 7, self._mk_item(row.get("account", "—"), color="#94A3B8"))
            self.tbl_api_report.setItem(r_idx, 8, self._mk_item(row.get("created_at", "—"), color="#94A3B8"))
        self.report_tabs.setCurrentIndex(0)
        self._append_log_ui(f"[Báo Cáo API] {msg}", "SUCCESS" if ok else "WARN")

    def export_booking_report_csv(self):
        import csv
        if not getattr(self, "_api_report_rows", None):
            QMessageBox.information(self, "Xuất Báo Cáo CSV", "Chưa có dữ liệu API để xuất. Hãy bấm 'Check Phòng Đã Đặt (API)' trước.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Lưu Báo Cáo Đặt Phòng", f"BaoCao_MyVinpearl_{datetime.now().strftime('%Y%m%d_%H%M')}.csv", "CSV Files (*.csv)"
        )
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Mã Booking", "Khách sạn", "Hạng phòng", "Nhận → Trả", "Khách", "Điểm / Giá", "Trạng thái", "Tài khoản", "Ngày tạo"])
            for row in self._api_report_rows:
                writer.writerow([
                    row.get("booking_code", ""), row.get("hotel_name", ""), row.get("room_name", ""),
                    row.get("dates", ""), row.get("guest_name", ""), row.get("price", ""),
                    row.get("status", ""), row.get("account", ""), row.get("created_at", ""),
                ])
        self._append_log_ui(f"📥 Đã xuất báo cáo CSV: {path}", "SUCCESS")
        QMessageBox.information(self, "Xuất CSV thành công", f"Đã lưu {len(self._api_report_rows)} dòng báo cáo vào:\n{path}")

    # =========================================================================
    # SCREEN 6: CÀI ĐẶT HỆ THỐNG (ĐIỂM VILLA, ĐỘNG CƠ SĂN, CAPTCHA & BRIDGE)
    # =========================================================================
    def build_settings_screen(self) -> QWidget:
        screen = QWidget()
        v = QVBoxLayout(screen)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(14)

        h_hdr = QHBoxLayout()
        lbl = QLabel("⚙️  CẤU HÌNH HỆ THỐNG BOOKINGROOMAUTO")
        lbl.setFont(QFont("Segoe UI", 13, QFont.Bold))
        h_hdr.addWidget(lbl)
        h_hdr.addStretch()

        btn_save = QPushButton("💾 Lưu cấu hình")
        btn_save.setProperty("class", "btn-green")
        btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        btn_save.clicked.connect(self.save_default_settings)
        h_hdr.addWidget(btn_save)
        v.addLayout(h_hdr)

        lbl_note = QLabel("Thông tin Người đặt (Booker) & Khách ở (Guest) được cấu hình riêng theo từng tài khoản ở tab Tài khoản.")
        lbl_note.setStyleSheet("color: #94A3B8; font-size: 12px;")
        v.addWidget(lbl_note)

        h_cards = QHBoxLayout()
        h_cards.setSpacing(14)

        # --- Card 1: Động cơ săn & Điểm Villa ---
        card1 = QWidget()
        card1.setProperty("class", "screen-card")
        v1 = QVBoxLayout(card1)
        v1.setSpacing(12)
        t1 = QLabel("⚡  ĐỘNG CƠ SĂN PHÒNG & ĐIỂM VILLA")
        t1.setFont(QFont("Segoe UI", 11, QFont.Bold))
        t1.setStyleSheet("color: #38BDF8;")
        v1.addWidget(t1)

        f1 = QFormLayout()
        f1.setSpacing(12)

        self.set_points_per_night = NoWheelSpinBox()
        self.set_points_per_night.setRange(1, 500)
        self.set_points_per_night.setSuffix(" điểm / phòng / đêm")
        self.set_points_per_night.setValue(int(self.app_settings.get("points_per_room_night", settings.POINTS_PER_ROOM_NIGHT)))

        self.set_interval = QDoubleSpinBox()
        self.set_interval.setDecimals(3)
        self.set_interval.setRange(0.005, 10.0)
        self.set_interval.setSingleStep(0.01)
        self.set_interval.setSuffix(" giây")
        self.set_interval.setValue(float(self.app_settings.get("scan_interval", settings.DEFAULT_SCAN_INTERVAL)))

        self.set_workers = NoWheelSpinBox()
        self.set_workers.setRange(1, 100)
        self.set_workers.setSuffix(" luồng")
        self.set_workers.setValue(int(self.app_settings.get("max_workers", settings.DEFAULT_MAX_CONCURRENT)))

        self.set_ultra_fast = AnimatedToggle(checked=bool(self.app_settings.get("ultra_fast", True)))

        f1.addRow("Định mức điểm Villa:", self.set_points_per_night)
        f1.addRow("Chu kỳ quét mặc định:", self.set_interval)
        f1.addRow("Số luồng quét (Workers):", self.set_workers)
        f1.addRow("Ultra Fast Start mặc định:", self.set_ultra_fast)
        v1.addLayout(f1)
        v1.addStretch()

        # --- Card 2: Captcha & Bridge Server ---
        card2 = QWidget()
        card2.setProperty("class", "screen-card")
        v2 = QVBoxLayout(card2)
        v2.setSpacing(12)
        t2 = QLabel("🛡️  CAPTCHA ENTERPRISE & REDFINGER BRIDGE")
        t2.setFont(QFont("Segoe UI", 11, QFont.Bold))
        t2.setStyleSheet("color: #38BDF8;")
        v2.addWidget(t2)

        f2 = QFormLayout()
        f2.setSpacing(12)

        self.set_captcha_provider = NoWheelComboBox()
        self.set_captcha_provider.addItems(["anticaptcha", "capsolver", "2captcha"])
        cur_prov = str(self.app_settings.get("captcha_provider", settings.CAPTCHA_PROVIDER)).lower()
        idx_p = self.set_captcha_provider.findText(cur_prov)
        if idx_p >= 0:
            self.set_captcha_provider.setCurrentIndex(idx_p)

        self.set_captcha_key = QLineEdit(str(self.app_settings.get("captcha_api_key", settings.CAPTCHA_API_KEY)))
        self.set_captcha_key.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.set_captcha_key.setPlaceholderText("Nhập API Key AntiCaptcha.top / CapSolver / 2Captcha")

        self.set_bridge_url = QLineEdit(str(self.app_settings.get("bridge_server_url", BRIDGE_SERVER_URL)))
        self.set_bridge_url.setPlaceholderText("http://127.0.0.1:8765")

        f2.addRow("Nhà cung cấp Captcha:", self.set_captcha_provider)
        f2.addRow("Captcha API Key:", self.set_captcha_key)
        f2.addRow("Bridge Server URL:", self.set_bridge_url)
        v2.addLayout(f2)
        v2.addStretch()

        h_cards.addWidget(card1, 1)
        h_cards.addWidget(card2, 1)
        v.addLayout(h_cards)

        # --- Card 3: Chế độ Radar iPhone (Báo động âm thanh & Telegram) ---
        card3 = QWidget()
        card3.setProperty("class", "screen-card")
        v3 = QVBoxLayout(card3)
        v3.setSpacing(12)

        h3_top = QHBoxLayout()
        t3 = QLabel("📱  CHẾ ĐỘ RADAR IPHONE (SĂN PHÒNG SIÊU TỐC & BÁO NGAY VỀ IPHONE)")
        t3.setFont(QFont("Segoe UI", 11, QFont.Bold))
        t3.setStyleSheet("color: #34D399;")
        h3_top.addWidget(t3)
        h3_top.addStretch()

        btn_test_alert = QPushButton("🔔 Test báo động ngay")
        btn_test_alert.setProperty("class", "btn-teal")
        btn_test_alert.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_alert.clicked.connect(self.test_iphone_alert)
        h3_top.addWidget(btn_test_alert)
        v3.addLayout(h3_top)

        g3 = QGridLayout()
        g3.setSpacing(10)

        self.set_iphone_radar = AnimatedToggle(checked=bool(self.app_settings.get("iphone_radar_mode", True)))
        self.set_alert_sound = AnimatedToggle(checked=bool(self.app_settings.get("alert_sound", True)))
        self.set_tg_token = QLineEdit(str(self.app_settings.get("telegram_bot_token", "")))
        self.set_tg_token.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.set_tg_token.setPlaceholderText("Bot Token từ @BotFather (tuỳ chọn — bỏ trống vẫn kêu loa PC)")
        self.set_tg_chat = QLineEdit(str(self.app_settings.get("telegram_chat_id", "")))
        self.set_tg_chat.setPlaceholderText("Chat ID nhận thông báo trên iPhone (VD: 123456789)")

        h_r1 = QHBoxLayout()
        h_r1.addWidget(self.set_iphone_radar)
        h_r1.addWidget(QLabel("Bật Radar iPhone (Chỉ săn & báo chuông/Telegram, không gọi booking/create)"))
        h_r1.addStretch()

        h_r2 = QHBoxLayout()
        h_r2.addWidget(self.set_alert_sound)
        h_r2.addWidget(QLabel("Phát âm thanh báo động 3 tiếng trên loa PC"))
        h_r2.addStretch()

        g3.addLayout(h_r1, 0, 0, 1, 2)
        g3.addLayout(h_r2, 0, 2, 1, 2)
        g3.addWidget(QLabel("Telegram Bot Token:"), 1, 0)
        g3.addWidget(self.set_tg_token, 1, 1)
        g3.addWidget(QLabel("Telegram Chat ID:"), 1, 2)
        g3.addWidget(self.set_tg_chat, 1, 3)
        v3.addLayout(g3)

        v.addWidget(card3)

        # --- Card 4: Đọc OTP tự động từ Gmail / IMAP (MyVinpearl 6.2.4) ---
        card4 = QWidget()
        card4.setProperty("class", "screen-card")
        v4 = QVBoxLayout(card4)
        v4.setSpacing(10)

        h4_top = QHBoxLayout()
        t4 = QLabel("📩  ĐỌC OTP TỰ ĐỘNG TỪ GMAIL / IMAP (MYVINPEARL 6.2.4)")
        t4.setFont(QFont("Segoe UI", 11, QFont.Bold))
        t4.setStyleSheet("color: #F59E0B;")
        h4_top.addWidget(t4)
        h4_top.addStretch()

        btn_test_imap = QPushButton("⚡ Test kết nối & Đọc thử OTP")
        btn_test_imap.setProperty("class", "btn-blue")
        btn_test_imap.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_imap.clicked.connect(self._test_global_imap_otp)
        h4_top.addWidget(btn_test_imap)
        v4.addLayout(h4_top)

        lbl4_hint = QLabel(
            "Khi điện thoại chạy tới màn Xác thực OTP 6 số, YBooking PC tự đọc Gmail/IMAP (cả INBOX + Spam) "
            "rồi bắn thẳng mã xuống điện thoại để tự điền & bấm Xác nhận. Nếu từng tài khoản có cấu hình IMAP riêng thì ưu tiên dùng IMAP riêng trước."
        )
        lbl4_hint.setWordWrap(True)
        lbl4_hint.setStyleSheet("color: #94A3B8; font-size: 11.5px;")
        v4.addWidget(lbl4_hint)

        imap_cfg = dict(self.app_settings.get("imap_otp") or {})
        g4 = QGridLayout()
        g4.setSpacing(10)

        self.set_imap_auto = AnimatedToggle(checked=bool(imap_cfg.get("enabled", True)))
        self.set_imap_email = QLineEdit(str(imap_cfg.get("email", "")))
        self.set_imap_email.setPlaceholderText("VD: hotro.booking@gmail.com (Gmail gom OTP hoặc mail chính)")
        self.set_imap_pass = QLineEdit(str(imap_cfg.get("app_password", "")))
        self.set_imap_pass.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.set_imap_pass.setPlaceholderText("App Password 16 ký tự (Google/Yahoo)")
        self.set_imap_host = QLineEdit(str(imap_cfg.get("host", "imap.gmail.com")))
        self.set_imap_host.setPlaceholderText("imap.gmail.com / imap.mail.yahoo.com")
        self.set_imap_port = NoWheelSpinBox()
        self.set_imap_port.setRange(1, 65535)
        self.set_imap_port.setValue(int(imap_cfg.get("port", 993)))
        self.set_imap_timeout = NoWheelSpinBox()
        self.set_imap_timeout.setRange(10, 180)
        self.set_imap_timeout.setSuffix(" giây")
        self.set_imap_timeout.setValue(int(imap_cfg.get("timeout", 60)))

        g4.addWidget(QLabel("Tự đọc & bắn OTP xuống ĐT:"), 0, 0)
        g4.addWidget(self.set_imap_auto, 0, 1)
        g4.addWidget(QLabel("Chờ tối đa:"), 0, 2)
        g4.addWidget(self.set_imap_timeout, 0, 3)

        g4.addWidget(QLabel("Email Gmail / IMAP chung:"), 1, 0)
        g4.addWidget(self.set_imap_email, 1, 1)
        g4.addWidget(QLabel("App Password:"), 1, 2)
        g4.addWidget(self.set_imap_pass, 1, 3)

        g4.addWidget(QLabel("IMAP Host:"), 2, 0)
        g4.addWidget(self.set_imap_host, 2, 1)
        g4.addWidget(QLabel("IMAP Port (SSL):"), 2, 2)
        g4.addWidget(self.set_imap_port, 2, 3)

        v4.addLayout(g4)
        v.addWidget(card4)
        v.addStretch()
        return screen

    # =========================================================================
    # DATA PERSISTENCE & LOADERS
    # =========================================================================
    def _load_hotels_data(self) -> List[HotelItem]:
        path = settings.HOTELS_FILE_PATH
        if not path.exists():
            alt = settings.BASE_DIR / "hotels_data.json"
            if alt.exists():
                path = alt
        if not path.exists():
            return []
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            items = raw.get("data", raw) if isinstance(raw, dict) else raw
            return [HotelItem.from_dict(x) for x in items if isinstance(x, dict)]
        except Exception:
            return []

    def _load_tasks(self) -> List[Dict[str, Any]]:
        if not self.tasks_file.exists():
            return []
        try:
            data = json.loads(self.tasks_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save_tasks(self):
        self.tasks_file.parent.mkdir(parents=True, exist_ok=True)
        self.tasks_file.write_text(json.dumps(self.tasks, indent=2, ensure_ascii=False), encoding="utf-8")

    def _default_booker_dict(self) -> Dict[str, Any]:
        bfn = self.app_settings.get("booker_first_name") or self.app_settings.get("booker_first") or settings.BOOKER_FIRST_NAME
        bln = self.app_settings.get("booker_last_name") or self.app_settings.get("booker_last") or settings.BOOKER_LAST_NAME
        bmail = self.app_settings.get("booker_email") or settings.BOOKER_EMAIL
        bphone = self.app_settings.get("booker_phone") or settings.BOOKER_PHONE
        return {
            "first_name": bfn,
            "last_name": bln,
            "email": bmail,
            "phone": bphone,
            "guest_first_name": self.app_settings.get("guest_first") or bfn,
            "guest_last_name": self.app_settings.get("guest_last") or bln,
            "guest_email": self.app_settings.get("guest_email") or bmail,
            "guest_phone": self.app_settings.get("guest_phone") or bphone,
        }

    def _resolve_account_booker(self, account_username: str):
        """Lấy BookerProfile, VillaOwnerID, UserID từ cấu hình của Tài khoản đã chọn."""
        def_p = self._default_booker_dict()
        acc = next((a for a in self.account_manager.accounts if a.username == account_username), None)
        bp = dict((acc.extra or {}).get("booker_profile") or {}) if acc else {}

        bfn = bp.get("first_name") or def_p.get("first_name", settings.BOOKER_FIRST_NAME)
        bln = bp.get("last_name") or def_p.get("last_name", settings.BOOKER_LAST_NAME)
        bmail = bp.get("email") or (acc.username if acc else def_p.get("email", settings.BOOKER_EMAIL))
        bphone = bp.get("phone") or def_p.get("phone", settings.BOOKER_PHONE)
        same = bool(bp.get("same_as_booker", True))

        profile = BookerProfile(
            first_name=bfn,
            last_name=bln,
            email=bmail,
            phone=bphone,
            guest_first_name=bfn if same else (bp.get("guest_first_name") or bfn),
            guest_last_name=bln if same else (bp.get("guest_last_name") or bln),
            guest_email=bmail if same else (bp.get("guest_email") or bmail),
            guest_phone=bphone if same else (bp.get("guest_phone") or bphone),
        )
        villa_owner_id = (acc.villa_owner_id if acc and acc.villa_owner_id else None)
        user_id = (acc.user_id if acc and acc.user_id else None)
        full_name = f"{bln} {bfn}".strip() or "(Mặc định)"
        return profile, villa_owner_id, user_id, full_name

    def _get_lan_bridge_url(self) -> str:
        try:
            import socket
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return f"http://{ip}:8765"
        except Exception:
            return BRIDGE_SERVER_URL

    def _load_active_token_on_startup(self):
        acc = self.account_manager.get_active_account()
        if acc and acc.token:
            self.http_client.set_tokens(acc.token, acc.vin3s_token or None)
            self._append_log_ui(f"Đã nạp sẵn đôi Token (Access + Vin3S) cho: {acc.username}", "SUCCESS")
        else:
            cached = self.auth_service.load_cache()
            if cached and cached.get("access_token"):
                self.http_client.set_tokens(cached.get("access_token"), cached.get("vin3s_token"))
                self._append_log_ui("Đã nạp sẵn session_tokens.json từ cache.", "INFO")

    # =========================================================================
    # TABLE REFRESHERS
    # =========================================================================
    def refresh_tasks_table(self):
        self.table.setRowCount(len(self.tasks))
        ok_cnt = 0
        err_cnt = 0
        enabled_cnt = 0

        for row, t in enumerate(self.tasks):
            status = t.get("status", "Sẵn sàng")
            is_enabled = bool(t.get("enabled", True))
            if is_enabled:
                enabled_cnt += 1
            if "Thành công" in status:
                ok_cnt += 1
            elif "Lỗi" in status:
                err_cnt += 1

            # Col 0: # + dot
            dot_color = "#10B981" if is_enabled else "#64748B"
            if "Đang săn" in status:
                dot_color = "#3B82F6"
            elif "Lỗi" in status:
                dot_color = "#EF4444"
            it0 = QTableWidgetItem(f"● {row + 1}")
            it0.setTextAlignment(Qt.AlignCenter)
            it0.setForeground(QColor(dot_color))
            self.table.setItem(row, 0, it0)

            # Col 1: Checkbox
            w_chk = QWidget()
            h_chk = QHBoxLayout(w_chk)
            h_chk.setContentsMargins(0, 0, 0, 0)
            h_chk.setAlignment(Qt.AlignCenter)
            chk = QCheckBox()
            chk.setChecked(is_enabled)
            chk.stateChanged.connect(lambda st, tid=t["id"]: self._toggle_task_enabled(tid, st == Qt.Checked))
            h_chk.addWidget(chk)
            self.table.setCellWidget(row, 1, w_chk)

            # Col 2: Trạng thái
            it_st = QTableWidgetItem(status)
            it_st.setTextAlignment(Qt.AlignCenter)
            if "Đang săn" in status:
                it_st.setForeground(QColor("#38BDF8"))
            elif "Thành công" in status:
                it_st.setForeground(QColor("#34D399"))
            elif "Lỗi" in status:
                it_st.setForeground(QColor("#F87171"))
            elif "Chờ lịch" in status:
                it_st.setForeground(QColor("#FBBF24"))
            else:
                it_st.setForeground(QColor("#94A3B8"))
            self.table.setItem(row, 2, it_st)

            # Col 3: Lịch & Giờ
            mode = t.get("schedule_mode", "Chạy ngay")
            tm = t.get("schedule_time", "08:00:00")
            it_sch = QTableWidgetItem(f"{mode}\n{tm}" if mode == "Hẹn giờ" else "Chạy ngay")
            it_sch.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 3, it_sch)

            # Col 4: Thiết bị · App
            dev_id = t.get("device_id", "")
            slot_i = t.get("slot_index", 1)
            dev_disp = f"{dev_id} · App {slot_i}" if dev_id else "PC Radar"
            self.table.setItem(row, 4, self._mk_item(dev_disp, Qt.AlignCenter, "#93C5FD" if dev_id else "#94A3B8", bold=bool(dev_id)))

            # Col 5: Tài khoản
            self.table.setItem(row, 5, self._mk_item(t.get("account_username") or "(Chưa chọn)"))

            # Col 6: Khách sạn
            h_names = t.get("hotel_names", [])
            h_disp = ", ".join(h_names[:2]) + (f" (+{len(h_names) - 2})" if len(h_names) > 2 else "")
            self.table.setItem(row, 6, self._mk_item(h_disp or "(Chưa chọn KS)"))

            # Col 7, 8: Check-in / Check-out
            self.table.setItem(row, 7, self._mk_item(t.get("checkin_date", ""), Qt.AlignCenter))
            self.table.setItem(row, 8, self._mk_item(t.get("checkout_date", ""), Qt.AlignCenter))

            # Col 9: Khách / Phòng
            gp = f"{t.get('adults', 2)}NL · {t.get('children', 0)}TE · {t.get('rooms', 1)}P"
            self.table.setItem(row, 9, self._mk_item(gp, Qt.AlignCenter))

            # Col 10: Người đặt (tự kéo từ Tài khoản đã chọn)
            _, _, _, acc_booker_name = self._resolve_account_booker(t.get("account_username", ""))
            self.table.setItem(row, 10, self._mk_item(acc_booker_name))

            # Col 11: Tốc độ
            spd = f"{t.get('scan_interval', 0.01)}s · {t.get('max_workers', 25)}W"
            self.table.setItem(row, 11, self._mk_item(spd, Qt.AlignCenter))

            # Col 12: Kết quả
            self.table.setItem(row, 12, self._mk_item(t.get("result", "—")))

        # Apply hidden columns
        for i, (name, _) in enumerate(BOOKING_COLUMNS):
            self.table.setColumnHidden(i, name in self.hidden_columns)

        self.lbl_stats.setText(
            f"Tổng: {len(self.tasks)} tác vụ   |   Đang bật: {enabled_cnt}   |   Thành công: {ok_cnt}   |   Thất bại: {err_cnt}"
        )
        self.refresh_overview_dashboard()

    def _toggle_task_enabled(self, task_id: str, enabled: bool):
        for t in self.tasks:
            if t["id"] == task_id:
                t["enabled"] = enabled
                break
        self._save_tasks()
        self.refresh_tasks_table()

    def _on_table_header_clicked(self, col_idx: int):
        if col_idx == 1:
            self.select_all_checked = not self.select_all_checked
            for t in self.tasks:
                t["enabled"] = self.select_all_checked
            self._save_tasks()
            self.refresh_tasks_table()

    def refresh_hotels_table(self):
        q = self.ed_hotel_search.text().strip().lower() if hasattr(self, "ed_hotel_search") else ""
        filtered = [
            h for h in self.hotels
            if not q or q in h.hotel_name.lower() or q in (h.hotel_code or "").lower() or q in (h.location_name or "").lower()
        ]
        self.tbl_hotels.setRowCount(len(filtered))
        for row, h in enumerate(filtered):
            w_chk = QWidget()
            hl = QHBoxLayout(w_chk)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setAlignment(Qt.AlignCenter)
            chk = QCheckBox()
            chk.setChecked(h.is_selected)
            chk.stateChanged.connect(lambda st, hotel=h: setattr(hotel, "is_selected", st == Qt.Checked))
            hl.addWidget(chk)
            self.tbl_hotels.setCellWidget(row, 0, w_chk)

            self.tbl_hotels.setItem(row, 1, self._mk_item(h.hotel_code or h.display_code, Qt.AlignCenter, "#93C5FD", bold=True))

            it_name = self._mk_item(f" {h.hotel_name}")
            it_name.setIcon(get_hotel_icon(h.hotel_name, h.hotel_code or h.display_code, size=20))
            self.tbl_hotels.setItem(row, 2, it_name)

            it_loc = self._mk_item(f" {h.location_name}" if h.location_name else "—", color="#CBD5E1")
            if h.location_name:
                it_loc.setIcon(render_svg_icon(MENU_SVGS["pin"], "#38BDF8", 14))
            self.tbl_hotels.setItem(row, 3, it_loc)

            self.tbl_hotels.setItem(row, 4, self._mk_item(h.hotel_id, color="#94A3B8"))

    def refresh_accounts_table(self):
        self._refresh_report_account_combo()
        accs = self.account_manager.accounts
        self.tbl_accounts.setRowCount(len(accs))
        for row, a in enumerate(accs):
            extra = a.extra or {}
            bp = extra.get("booker_profile") or {}
            booker_name = f"{bp.get('last_name', '')} {bp.get('first_name', '')}".strip() or "—"
            booker_phone = bp.get("phone") or "—"

            self.tbl_accounts.setItem(row, 0, self._mk_item(a.username))
            self.tbl_accounts.setItem(row, 1, self._mk_item(a.display_name or a.username))
            self.tbl_accounts.setItem(row, 2, self._mk_item(booker_name))
            self.tbl_accounts.setItem(row, 3, self._mk_item(booker_phone, Qt.AlignCenter, "#CBD5E1"))

            imap_cfg = extra.get("imap_config") if isinstance(extra.get("imap_config"), dict) else {}
            imap_email = str(imap_cfg.get("email") or "").strip()
            imap_pass = str(imap_cfg.get("app_password") or "").strip()
            imap_status = str(extra.get("imap_status") or "").strip().lower()
            imap_detail = str(extra.get("imap_detail") or "").strip()

            if imap_email:
                email_col_txt, email_col_clr = imap_email, "#E2E8F0"
            else:
                email_col_txt, email_col_clr = "— (Chưa gán)", "#64748B"
            self.tbl_accounts.setItem(row, 4, self._mk_item(email_col_txt, Qt.AlignLeft | Qt.AlignVCenter, email_col_clr))

            if imap_email and imap_pass:
                if imap_status == "ok":
                    ap_txt, ap_clr = "✔ Sẵn sàng (IMAP OK)", "#34D399"
                elif imap_status == "error":
                    ap_txt, ap_clr = "✖ Lỗi App Pass", "#F87171"
                else:
                    ap_txt, ap_clr = "🔑 Đã có App Pass", "#38BDF8"
            elif imap_email and not imap_pass:
                ap_txt, ap_clr = "⚠ Thiếu App Pass", "#FBBF24"
            else:
                ap_txt, ap_clr = "— Chưa cấu hình", "#64748B"
            it_ap = self._mk_item(ap_txt, Qt.AlignCenter, ap_clr, bold=(imap_status in ("ok", "error")))
            if imap_detail:
                it_ap.setToolTip(imap_detail)
            self.tbl_accounts.setItem(row, 5, it_ap)

            self.tbl_accounts.setItem(row, 6, self._mk_item(a.note or "—", color="#94A3B8"))

    def refresh_devices_table(self):
        devs = self.device_manager.devices
        self.tbl_devices.setRowCount(len(devs))

        online_cnt = sum(1 for d in devs if d.status == "Online")
        total_slots = online_cnt
        unlocked_cnt = sum(1 for d in devs if "mở khóa" in d.screen_state.lower())
        locked_cnt = len(devs) - unlocked_cnt

        for card, txt in [
            (self.card_dev_total, f"{len(devs)} máy ({online_cnt} Online)"),
            (self.card_dev_slots, f"{total_slots} App"),
            (self.card_dev_screen, f"{unlocked_cnt} Mở khóa · {locked_cnt} Đang khóa"),
        ]:
            val_lbl = card.findChild(QLabel, "stat_val")
            if val_lbl:
                val_lbl.setText(txt)

        for row, d in enumerate(devs):
            self.tbl_devices.setItem(row, 0, self._mk_item(row + 1, Qt.AlignCenter, "#94A3B8"))
            self.tbl_devices.setItem(row, 1, self._mk_item(d.device_id, Qt.AlignCenter, "#93C5FD", bold=True))
            self.tbl_devices.setItem(row, 2, self._mk_item(f"{d.device_name}  ({d.os_type})"))

            n_slots = len(d.app_slots)
            inst_slots = getattr(d, "installed_app_count", n_slots)
            app_lbl = getattr(d, "display_app_name", "MyVinpearl")
            self.tbl_devices.setItem(
                row, 3,
                self._mk_item(f"{app_lbl} · 1 luồng", Qt.AlignCenter, "#38BDF8", bold=True)
            )

            is_unlocked = "mở khóa" in d.screen_state.lower()
            scr_txt = "🔓 Đã mở khóa" if is_unlocked else "🔒 Màn hình khóa"
            self.tbl_devices.setItem(
                row, 4,
                self._mk_item(scr_txt, Qt.AlignCenter, "#34D399" if is_unlocked else "#FBBF24")
            )

            conn_col = "#34D399" if d.bridge_connected else "#F87171"
            self.tbl_devices.setItem(row, 5, self._mk_item(d.sync_status, Qt.AlignCenter, conn_col))

            bat_col = "#34D399" if d.battery_pct >= 50 else ("#FBBF24" if d.battery_pct >= 25 else "#F87171")
            self.tbl_devices.setItem(row, 6, self._mk_item(f"{d.battery_pct}%", Qt.AlignCenter, bat_col))

            acc_txt = "✔ Bật" if d.accessibility_ok else "✖ Tắt"
            self.tbl_devices.setItem(
                row, 7,
                self._mk_item(acc_txt, Qt.AlignCenter, "#34D399" if d.accessibility_ok else "#F87171")
            )

            st_col = "#34D399" if d.status == "Online" else "#94A3B8"
            self.tbl_devices.setItem(row, 8, self._mk_item(d.status, Qt.AlignCenter, st_col, bold=(d.status == "Online")))

        if devs and self.tbl_devices.currentRow() < 0:
            self.tbl_devices.selectRow(0)
        self._on_device_row_selected()
        self.refresh_overview_dashboard()

    def _on_device_row_selected(self):
        row = self.tbl_devices.currentRow()
        devs = self.device_manager.devices
        if row < 0 or row >= len(devs):
            self.lbl_slots_title.setText("🎯  Chọn 1 thiết bị ở bảng trên để điều khiển (1 máy = 1 App = 1 tài khoản)")
            return
        dev = devs[row]
        app_lbl = getattr(dev, "display_app_name", "MyVinpearl")
        assigned = (dev.app_slots[0].assigned_account if dev.app_slots else "") or "theo Tác vụ"
        acc_st = "Trợ năng: ✔" if dev.accessibility_ok else "Trợ năng: ✖"
        self.lbl_slots_title.setText(
            f"📱  {dev.device_id} ({dev.device_name}) · {app_lbl} (1 App) · {acc_st} · TK: {assigned}"
        )

    def rename_selected_device(self):
        row = self.tbl_devices.currentRow()
        if row < 0 or row >= len(self.device_manager.devices):
            show_modern_alert(self, "Chọn thiết bị", "Vui lòng chọn 1 thiết bị để đổi ID.")
            return
        dev = self.device_manager.devices[row]
        new_id, ok = QInputDialog.getText(self, "Đổi ID Thiết bị", "Nhập ID mới cho thiết bị (VD: SamsungNo1):", text=dev.device_id)
        if ok and new_id.strip():
            self.device_manager.rename_device_id(dev.device_id, new_id.strip())
            self.refresh_devices_table()
            self._append_log_ui(f"Đã đổi ID thiết bị thành {new_id.strip()}.", "SUCCESS")

    def _post_bridge_command(self, payload: Dict[str, Any], label: str):
        # Khi bắn lệnh đặt phòng thật (không stop_at_payment) -> TỰ ĐỘNG BẬT LUỒNG ĐỌC IMAP TRỰC TIẾP (since_ts = t0)
        act = str(payload.get("action") or "")
        dev_id = str(payload.get("device_id") or "").strip()
        if act in ("execute_ui_booking", "prepare_ui_booking", "fire_ui_booking", "start_hunt") and not payload.get("stop_at_payment") and dev_id:
            acc_email = str(payload.get("username") or payload.get("booker_email") or "").strip()
            self._start_direct_imap_otp_watch(dev_id, acc_email, since_ts=time.time())

        def _send():
            last_err = ""
            for attempt in range(2):
                try:
                    r = requests.post(f"{BRIDGE_SERVER_URL}/dispatch_booking", json=payload, timeout=15)
                    ok = (r.status_code == 200)
                    self._cb_log(
                        f"[{label}] {'Đã đẩy lệnh sang Bridge Server!' if ok else r.text}",
                        "SUCCESS" if ok else "ERROR",
                    )
                    return
                except Exception as e:
                    last_err = str(e)
            self._cb_log(f"[{label}] Bridge Server phản hồi chậm ({BRIDGE_SERVER_URL}): {last_err}", "WARN")
        threading.Thread(target=_send, daemon=True).start()

    def _build_bridge_ui_payload(self, task: Dict[str, Any], action: str, device_id_override: str = "") -> Dict[str, Any]:
        acc_user = task.get("account_username", "")
        acc_obj = next((a for a in self.account_manager.accounts if a.username == acc_user), None)
        acc_password = acc_obj.password if acc_obj else ""
        raw_contract = str(task.get("contract_code") or "").strip()
        if not raw_contract and acc_obj and acc_obj.note:
            import re as _re
            m_ct = _re.search(r"\b[A-Za-z]{2,5}-\d{1,3}-[A-Za-z0-9]{2,6}\b", str(acc_obj.note))
            if m_ct:
                raw_contract = m_ct.group(0).upper()
        acc_contract = raw_contract
        booker, _, _, _ = self._resolve_account_booker(acc_user)
        h_names = task.get("hotel_names") or []
        primary_hotel = h_names[0] if h_names and h_names[0] != "Tất cả khách sạn" else "Vinpearl Resort & Spa Hạ Long"
        backup_hotels = list(task.get("backup_hotel_names") or [])
        if len(h_names) > 1:
            for extra_h in h_names[1:]:
                if extra_h not in backup_hotels:
                    backup_hotels.append(extra_h)
        stop_at_pay = bool(getattr(self, "chk_stop_at_payment", None) and self.chk_stop_at_payment.isChecked())
        fire_at_epoch_ms = 0
        sched_str = str(task.get("schedule_time") or task.get("scheduled_time") or "").strip()
        if sched_str and action == "prepare_ui_booking":
            try:
                now_dt = net_clock.now_vn()
                parts = [int(p) for p in sched_str.split(":")]
                if len(parts) >= 2:
                    hh, mm = parts[0], parts[1]
                    ss = parts[2] if len(parts) >= 3 else 0
                    target_dt = now_dt.replace(hour=hh, minute=mm, second=ss, microsecond=0)
                    if target_dt.timestamp() > now_dt.timestamp():
                        fire_at_epoch_ms = int(target_dt.timestamp() * 1000)
            except Exception:
                fire_at_epoch_ms = 0

        return {
            "device_id": device_id_override or task.get("device_id", ""),
            "slot_index": int(task.get("slot_index", 1)),
            "action": action,
            "hotel_name": primary_hotel,
            "backup_hotels": backup_hotels,
            "preferred_rooms": list(task.get("preferred_rooms") or []),
            "preferred_points": int(task.get("preferred_points", 0)),
            "allow_fallback_points": bool(task.get("allow_fallback_points", True)),
            "rooms_per_order": int(task.get("rooms_per_order", task.get("rooms", 1))),
            "target_bookings": int(task.get("target_bookings", 1)),
            "checkin_date": task.get("checkin_date", "2027-03-03"),
            "checkout_date": task.get("checkout_date", "2027-03-04"),
            "adults": int(task.get("adults", 1)),
            "rooms": int(task.get("rooms_per_order", task.get("rooms", 1))),
            "nationality": str(task.get("nationality") or "Vietnamese"),
            "stop_at_payment": stop_at_pay,
            "fire_at_epoch_ms": fire_at_epoch_ms,
            "advance_offset_ms": 120,
            "booker_first_name": booker.first_name,
            "booker_last_name": booker.last_name,
            "booker_email": booker.email,
            "booker_phone": booker.phone,
            "username": acc_user,
            "password": acc_password,
            "contract_code": acc_contract,
        }

    def test_send_otp_selected_device(self):
        d_row = self.tbl_devices.currentRow()
        if d_row < 0 or d_row >= len(self.device_manager.devices):
            show_modern_alert(self, "Chọn thiết bị", "Hãy chọn 1 thiết bị để test bắn OTP.")
            return
        dev = self.device_manager.devices[d_row]
        code, ok = QInputDialog.getText(
            self,
            f"Test Bắn OTP → {dev.device_id}",
            "Nhập mã OTP 6 số để bắn thử xuống điện thoại:",
            text="123456",
        )
        if ok and code.strip():
            clean = "".join(c for c in code if c.isdigit())[:8]
            if len(clean) < 4:
                show_modern_alert(self, "Sai định dạng", "Vui lòng nhập ít nhất 4-6 chữ số.")
                return
            t0 = time.perf_counter()
            sent = self._submit_otp_to_phone(dev.device_id, clean, f"test_{int(time.time())}")
            ms = int((time.perf_counter() - t0) * 1000)
            self._append_log_ui(
                f"🔑 [TEST OTP -> {dev.device_id}] Đã bắn {len(clean)} số lên Bridge trong {ms}ms!" if sent
                else f"✖ [TEST OTP -> {dev.device_id}] Lỗi gửi OTP ({ms}ms).",
                "SUCCESS" if sent else "ERROR",
            )

    def dispatch_test_to_selected_slot(self):
        d_row = self.tbl_devices.currentRow()
        if d_row < 0 or d_row >= len(self.device_manager.devices):
            show_modern_alert(self, "Chọn thiết bị", "Hãy chọn 1 thiết bị để gửi lệnh chạy.")
            return
        dev = self.device_manager.devices[d_row]
        primary_task = next((t for t in self.tasks if t.get("enabled", True)), self.tasks[0] if self.tasks else {})
        payload = self._build_bridge_ui_payload(primary_task, action="execute_ui_booking", device_id_override=dev.device_id)
        payload["slot_index"] = 1
        payload["android_user_id"] = 0
        payload["package_name"] = getattr(dev, "cloned_package", "") or "net.cloudhms.booking.vinpearl"
        self._post_bridge_command(payload, f"Mở App & Chạy -> {dev.device_id}")

    def _on_dashboard_real_dispatch(self, device_ids: List[str]):
        """Khi bấm 'Chạy luồng' trên Tổng quan: tự nhận Hẹn giờ (PREPARE + fire_at_epoch_ms nếu <=55p, xa hơn thì hẹn PC) hoặc Chạy ngay (FIRE)."""
        primary_task = next((t for t in self.tasks if t.get("enabled", True)), self.tasks[0] if self.tasks else {})
        is_sched = str(primary_task.get("schedule_mode") or "").strip() == "Hẹn giờ"
        if is_sched:
            sched_str = str(primary_task.get("schedule_time") or "12:00:00").strip()
            try:
                parts = [int(p) for p in sched_str.split(":")]
                now_vn = net_clock.now_vn()
                target_dt = now_vn.replace(
                    hour=parts[0], minute=parts[1], second=parts[2] if len(parts) >= 3 else 0, microsecond=0
                )
                diff_s = (target_dt - now_vn).total_seconds()
                if diff_s > 55 * 60:
                    # App chỉ giữ bộ hẹn nội bộ <= 60 phút -> giao PC canh tới sát giờ mới bắn PREPARE
                    for dev_id in device_ids:
                        tk_copy = dict(primary_task)
                        tk_copy["device_id"] = dev_id
                        self._schedule_task(tk_copy)
                    return
            except Exception:
                pass
        act = "prepare_ui_booking" if is_sched else "execute_ui_booking"
        for dev_id in device_ids:
            payload = self._build_bridge_ui_payload(primary_task, action=act, device_id_override=dev_id)
            self._post_bridge_command(payload, f"HUB ({'Hẹn giờ' if is_sched else 'Chạy ngay'}) -> {dev_id}")

    def refresh_history_table(self):
        recs = self.history_manager.load_history()
        self.tbl_history.setRowCount(len(recs))
        for row, r in enumerate(recs):
            is_ok = bool(getattr(r, "is_success", False))
            status_text = "Thành công" if is_ok else f"Lỗi ({getattr(r, 'status_code', 'ERR')})"
            res_code = getattr(r, "reservation_number", None) or "—"
            self.tbl_history.setItem(row, 0, self._mk_item(getattr(r, "timestamp", ""), Qt.AlignCenter, "#94A3B8"))
            self.tbl_history.setItem(row, 1, self._mk_item(getattr(r, "hotel_name", "")))
            self.tbl_history.setItem(row, 2, self._mk_item(getattr(r, "hotel_code", ""), Qt.AlignCenter, "#38BDF8"))
            self.tbl_history.setItem(row, 3, self._mk_item(getattr(r, "account_used", "") or "—"))
            self.tbl_history.setItem(row, 4, self._mk_item(res_code, Qt.AlignCenter, "#34D399" if is_ok else "#64748B", bold=is_ok))
            self.tbl_history.setItem(row, 5, self._mk_item(status_text, Qt.AlignCenter, "#34D399" if is_ok else "#F87171", bold=True))
            self.tbl_history.setItem(row, 6, self._mk_item(getattr(r, "message", "") or "—"))

    # =========================================================================
    # TASK CRUD & CONTEXT MENU
    # =========================================================================
    def add_task(self):
        dlg = BookingTaskDialog(
            self.account_manager.accounts, self.hotels, self._default_booker_dict(),
            devices=self.device_manager.devices, parent=self
        )
        if dlg.exec_() == dlg.Accepted:
            created = dlg.get_tasks_list()
            for data in created:
                data["id"] = str(uuid.uuid4())[:8]
                data["enabled"] = True
                data["status"] = "Sẵn sàng"
                data["result"] = "—"
                self.tasks.append(data)
            self._save_tasks()
            self.refresh_tasks_table()
            self._append_log_ui(f"Đã thêm {len(created)} tác vụ mới (cùng cấu hình giờ & phòng).", "SUCCESS")

    def edit_selected_task(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.tasks):
            return
        task = self.tasks[row]
        dlg = BookingTaskDialog(
            self.account_manager.accounts, self.hotels, self._default_booker_dict(),
            devices=self.device_manager.devices, task_data=task, parent=self
        )
        if dlg.exec_() == dlg.Accepted:
            updated = dlg.get_data()
            task.update(updated)
            self._save_tasks()
            self.refresh_tasks_table()
            self._append_log_ui(f"Đã cập nhật tác vụ #{row + 1}.", "INFO")

    def duplicate_selected_task(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.tasks):
            return
        clone = dict(self.tasks[row])
        clone["id"] = str(uuid.uuid4())[:8]
        clone["status"] = "Sẵn sàng"
        clone["result"] = "—"
        self.tasks.append(clone)
        self._save_tasks()
        self.refresh_tasks_table()

    def delete_selected_tasks(self):
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()}, reverse=True)
        if not rows:
            return
        if not show_modern_confirm(self, "Xóa tác vụ", f"Xác nhận xóa {len(rows)} tác vụ đã chọn?"):
            return
        for r in rows:
            if 0 <= r < len(self.tasks):
                self.tasks.pop(r)
        self._save_tasks()
        self.refresh_tasks_table()

    def open_task_context_menu(self, pos):
        row = self.table.indexAt(pos).row()
        if row < 0:
            return
        menu = QMenu(self)
        act_run = menu.addAction(render_svg_icon(MENU_SVGS["play"], "#34D399", 14), "Chạy ngay tác vụ này")
        act_stop = menu.addAction(render_svg_icon(MENU_SVGS["stop"], "#F87171", 14), "Dừng săn phòng")
        menu.addSeparator()
        act_edit = menu.addAction(render_svg_icon(MENU_SVGS["edit"], "#93C5FD", 14), "Chỉnh sửa tác vụ")
        act_dup = menu.addAction(render_svg_icon(MENU_SVGS["copy"], "#CBD5E1", 14), "Nhân bản tác vụ")
        menu.addSeparator()
        act_del = menu.addAction(render_svg_icon(MENU_SVGS["trash"], "#F87171", 14), "Xóa tác vụ")

        chosen = menu.exec_(self.table.viewport().mapToGlobal(pos))
        if chosen == act_run:
            self._launch_task(self.tasks[row])
        elif chosen == act_stop:
            self.stop_all_hunting()
        elif chosen == act_edit:
            self.edit_selected_task()
        elif chosen == act_dup:
            self.duplicate_selected_task()
        elif chosen == act_del:
            self.delete_selected_tasks()

    def open_column_visibility_dialog(self):
        dlg = ColumnVisibilityDialog(self.hidden_columns, parent=self)
        if dlg.exec_() == dlg.Accepted:
            self.hidden_columns = dlg.get_hidden_columns()
            self.app_settings["hidden_columns"] = self.hidden_columns
            SettingsManager.save_settings(self.app_settings)
            self.refresh_tasks_table()

    def export_tasks_csv(self):
        if not self.tasks:
            show_modern_alert(self, "Xuất CSV", "Chưa có tác vụ nào để xuất.")
            return
        fpath, _ = QFileDialog.getSaveFileName(self, "Lưu danh sách tác vụ", "booking_tasks.csv", "CSV Files (*.csv)")
        if not fpath:
            return
        with open(fpath, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Trạng thái", "Tài khoản", "Khách sạn", "Check-in", "Check-out", "Người lớn", "Trẻ em", "Phòng", "Villa Owner", "Kết quả"])
            for t in self.tasks:
                writer.writerow([
                    t.get("id", ""), t.get("status", ""), t.get("account_username", ""),
                    "; ".join(t.get("hotel_names", [])), t.get("checkin_date", ""), t.get("checkout_date", ""),
                    t.get("adults", 2), t.get("children", 0), t.get("rooms", 1),
                    t.get("villa_owner_id", ""), t.get("result", "")
                ])
        self._append_log_ui(f"Đã xuất {len(self.tasks)} tác vụ ra {fpath}", "SUCCESS")

    # =========================================================================
    # HUNTING EXECUTION (WIRED TO HUNTERENGINE + BOOKINGWORKER)
    # =========================================================================
    def start_selected_tasks(self, force_immediate: bool = True):
        selected = [t for t in self.tasks if t.get("enabled", True)]
        if not selected:
            show_modern_alert(self, "Chưa chọn tác vụ", "Hãy tích chọn ít nhất 1 tác vụ trong bảng để chạy.")
            return
        task = selected[0]
        if force_immediate or task.get("schedule_mode") != "Hẹn giờ":
            self._launch_task(task)
        else:
            self._schedule_task(task)

    def _schedule_task(self, task: Dict[str, Any]):
        """Hàng đợi 2 pha: Pha 1 PREPARE trước giờ G (VD 11:57 mở App điền sẵn) -> Pha 2 FIRE đúng giờ G (11:59:59.7)."""
        t_str = task.get("schedule_time", "12:00:00")
        prep_min = max(0, int(task.get("prepare_minutes", 3)))
        now_vn = net_clock.now_vn()
        try:
            hh, mm, ss = [int(x) for x in t_str.split(":")]
            target = now_vn.replace(hour=hh, minute=mm, second=ss, microsecond=0)
            diff_ms = int((target - now_vn).total_seconds() * 1000)
            if diff_ms <= 0:
                self._launch_task(task)
                return

            dev_id = task.get("device_id", "")
            # Pha 1: PREPARE (mở 4 app + điền sẵn KS/ngày/điểm, đứng chờ trước btnSearch)
            if dev_id and prep_min > 0:
                prep_ms = diff_ms - (prep_min * 60 * 1000)
                if prep_ms <= 0:
                    # Đã nằm trong khung 3 phút trước giờ G -> bắn PREPARE ngay lập tức
                    self._send_prepare_phase(task)
                else:
                    p_timer = QTimer(self)
                    p_timer.setSingleShot(True)
                    p_timer.timeout.connect(lambda tk=task: self._send_prepare_phase(tk))
                    p_timer.start(prep_ms)
                    self.scheduled_timers[f"{task['id']}_prep"] = p_timer
                    self._append_log_ui(
                        f"🕒 [Hàng đợi Pha 1] Sẽ tự mở App & điền sẵn trước {prep_min} phút (còn {prep_ms // 1000}s).",
                        "INFO",
                    )

            # Pha 2: FIRE (đón đầu 300ms trước giờ G)
            fire_ms = max(50, diff_ms - 300)
            task["status"] = f"Chờ lịch {t_str}"
            self.refresh_tasks_table()
            self._append_log_ui(f"⏰ [Hàng đợi Pha 2] Đã hẹn FIRE đúng {t_str} (còn {diff_ms // 1000}s).", "INFO")
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda tk=task: self._launch_task(tk))
            timer.start(fire_ms)
            self.scheduled_timers[task["id"]] = timer
        except Exception as e:
            self._append_log_ui(f"Lỗi hẹn giờ: {e}", "ERROR")

    def _send_prepare_phase(self, task: Dict[str, Any]):
        dev_id = task.get("device_id", "")
        if not dev_id:
            return
        task["status"] = "Đang chuẩn bị App..."
        self.refresh_tasks_table()
        payload = self._build_bridge_ui_payload(task, action="prepare_ui_booking", device_id_override=dev_id)
        self._post_bridge_command(payload, f"PREPARE (Pha 1) -> {dev_id}")

    def _launch_task(self, task: Dict[str, Any]):
        if self.hunter.is_running:
            show_modern_alert(self, "Đang chạy", "HunterEngine đang săn phòng. Bấm Dừng trước khi chạy tác vụ khác.")
            return

        # 1. Nạp token & hồ sơ Booker/VillaOwner của tài khoản gắn với tác vụ
        acc_user = task.get("account_username", "")
        booker, villa_owner_id, user_id, _ = self._resolve_account_booker(acc_user)
        if not villa_owner_id:
            villa_owner_id = task.get("villa_owner_id", "").strip() or None

        if acc_user:
            for a in self.account_manager.accounts:
                if a.username == acc_user:
                    if a.token:
                        self.http_client.set_tokens(a.token, a.vin3s_token or None)
                    break

        # 2. Map danh sách khách sạn
        h_map = {h.hotel_id: h for h in self.hotels}
        target_hotels = [h_map[hid] for hid in task.get("hotel_ids", []) if hid in h_map]
        if not target_hotels and task.get("use_all_if_none", True):
            target_hotels = list(self.hotels)
        if not target_hotels:
            show_modern_alert(self, "Thiếu khách sạn", "Không tìm thấy khách sạn hợp lệ trong tác vụ.")
            return

        arrival_iso = f"{task['checkin_date']}T00:00:00.0000000Z"
        departure_iso = f"{task['checkout_date']}T00:00:00.0000000Z"

        self.active_task_id = task["id"]
        task["status"] = "Đang săn..."
        self.refresh_tasks_table()
        self.lbl_status_pill.setText("🔵 Đang săn phòng...")
        self.lbl_status_pill.setStyleSheet(
            "background-color: #1E3A8A; border: 1px solid #3B82F6; color: #93C5FD; "
            "font-weight: bold; font-size: 11px; border-radius: 10px; padding: 2px 10px;"
        )

        radar_mode = bool(self.app_settings.get("iphone_radar_mode", True))
        target_dev_id = str(task.get("device_id") or "").strip()
        if not target_dev_id:
            online_dev = next((d for d in self.device_manager.devices if d.status == "Online"), None)
            if online_dev:
                target_dev_id = online_dev.device_id
        if target_dev_id:
            fire_payload = self._build_bridge_ui_payload(task, action="fire_ui_booking", device_id_override=target_dev_id)
            self._post_bridge_command(fire_payload, f"FIRE (Pha 2) -> {target_dev_id}")
            if hasattr(self, "screen_overview"):
                self.screen_overview.start_dispatch_flow(target_device_id=target_dev_id)
        else:
            self._append_log_ui("⚠ Chưa có thiết bị Android nào Online để nhận lệnh FIRE (chỉ chạy quét API PC).", "WARN")
        self.hunter.start(
            hotels=target_hotels,
            booker=booker,
            arrival_iso=arrival_iso,
            departure_iso=departure_iso,
            user_id=user_id,
            villa_owner_id=villa_owner_id,
            adults=int(task.get("adults", 2)),
            children=int(task.get("children", 0)),
            rooms=int(task.get("rooms", 1)),
            scan_interval=float(task.get("scan_interval", 0.01)),
            max_concurrent=int(task.get("max_workers", 25)),
            ultra_fast_start=bool(task.get("ultra_fast", True)),
            alert_only=radar_mode,
        )

    def _send_stop_hunt_to_all_devices(self):
        """Gửi lệnh stop_hunt xuống toàn bộ thiết bị đang Online để dừng ngay auto-click trên điện thoại."""
        targets = [d.device_id for d in self.device_manager.devices if d.device_id]
        if not targets:
            return
        for dev_id in targets:
            payload = {
                "device_id": dev_id,
                "action": "stop_hunt",
                "timestamp": int(time.time() * 1000),
            }
            self._post_bridge_command(payload, f"STOP -> {dev_id}")

    def stop_all_hunting(self):
        if hasattr(self, "screen_overview"):
            self.screen_overview.stop_dispatch_flow(silent=True)
        for tm in list(self.scheduled_timers.values()):
            tm.stop()
        self.scheduled_timers.clear()
        self._send_stop_hunt_to_all_devices()
        if self.hunter.is_running:
            self.hunter.stop()
            self._append_log_ui("Đã gửi lệnh dừng toàn bộ luồng săn phòng.", "WARN")
        self._on_hunter_stopped_ui()

    def _on_hunter_stopped_ui(self):
        for t in self.tasks:
            if "Đang săn" in t.get("status", "") or "Chờ lịch" in t.get("status", ""):
                t["status"] = "Sẵn sàng"
        self.active_task_id = None
        self.refresh_tasks_table()
        self.lbl_status_pill.setText("🟢 Sẵn sàng hoạt động")
        self.lbl_status_pill.setStyleSheet(
            "background-color: #064E3B; border: 1px solid #059669; color: #34D399; "
            "font-weight: bold; font-size: 11px; border-radius: 10px; padding: 2px 10px;"
        )

    def _on_booking_result_ui(self, is_ok: bool, code: str, msg: str):
        for t in self.tasks:
            if t["id"] == self.active_task_id:
                t["status"] = "Thành công" if is_ok else "Lỗi"
                t["result"] = f"{code}: {msg}" if is_ok else msg[:80]
                break
        self._save_tasks()
        self.refresh_tasks_table()
        self._append_log_ui(msg, "SUCCESS" if is_ok else "ERROR")

    def _on_room_found_ui(self, hotel_name: str, room_type: str, rate_plan: str, avail: int, pts: int):
        summary = f"CÓ PHÒNG: {room_type} ({avail}P · {pts}đ)"
        for t in self.tasks:
            if t["id"] == self.active_task_id:
                t["status"] = "Thành công (Có phòng)"
                t["result"] = summary
                break
        self.refresh_tasks_table()
        self._append_log_ui(
            f"🚨 [RADAR IPHONE] {hotel_name} — {room_type} ({rate_plan}) | Còn {avail} phòng | {pts} điểm → MỞ IPHONE CHỐT NGAY!",
            "SUCCESS",
        )

    def test_iphone_alert(self):
        alert_service.play_sound_async()
        tok = self.set_tg_token.text().strip()
        cid = self.set_tg_chat.text().strip()
        if tok and cid:
            ok, msg = alert_service.send_telegram(
                tok, cid,
                "🔔 <b>BookingRoomAuto — Test báo động iPhone thành công!</b>\nSẵn sàng báo ngay khi phát hiện phòng Vinpearl."
            )
            self._append_log_ui(f"[Test Alert] {msg}", "SUCCESS" if ok else "ERROR")
            show_modern_alert(self, "Test Báo Động", f"Đã phát loa PC.\nTelegram: {msg}")
        else:
            self._append_log_ui("[Test Alert] Đã phát chuông báo động trên loa PC (chưa nhập Telegram Bot Token).", "INFO")
            show_modern_alert(self, "Test Báo Động", "Đã phát chuông 3 tiếng trên loa PC!\n(Nhập thêm Telegram Bot Token + Chat ID nếu muốn bắn thông báo về iPhone.)")

    def check_readiness(self):
        def _run():
            has_tok = bool(self.http_client.access_token)
            owner = self.owner_service.select_smart_owner_2026() if has_tok else None
            bridge_ok = False
            try:
                r = requests.get(f"{BRIDGE_SERVER_URL}/", timeout=1.5)
                bridge_ok = (r.status_code == 200)
            except Exception:
                pass
            self._cb_log(
                f"[Readiness] Token: {'OK' if has_tok else 'CHƯA CÓ'} | VillaOwner 2026: {owner or 'Chưa lấy'} | Bridge: {'Online' if bridge_ok else 'Offline'}",
                "SUCCESS" if (has_tok and bridge_ok) else "WARN",
            )
        threading.Thread(target=_run, daemon=True).start()

    # =========================================================================
    # OTHER TAB ACTIONS (HOTELS, ACCOUNTS, TEMPLATES, DEVICES, HISTORY, SETTINGS)
    # =========================================================================
    def import_hotels_json(self):
        fpath, _ = QFileDialog.getOpenFileName(self, "Chọn file JSON khách sạn", "", "JSON Files (*.json)")
        if not fpath:
            return
        try:
            raw = json.loads(Path(fpath).read_text(encoding="utf-8"))
            items = raw.get("data", raw) if isinstance(raw, dict) else raw
            self.hotels = [HotelItem.from_dict(x) for x in items if isinstance(x, dict)]
            self.refresh_hotels_table()
            self._append_log_ui(f"Đã nạp {len(self.hotels)} khách sạn từ {Path(fpath).name}", "SUCCESS")
        except Exception as e:
            show_modern_alert(self, "Lỗi đọc JSON", str(e))

    def create_task_from_selected_hotels(self):
        sel = [h for h in self.hotels if h.is_selected]
        if not sel:
            show_modern_alert(self, "Chưa chọn khách sạn", "Hãy tích chọn ít nhất 1 khách sạn.")
            return
        preset = {"hotel_ids": [h.hotel_id for h in sel]}
        dlg = BookingTaskDialog(
            self.account_manager.accounts, self.hotels, self._default_booker_dict(),
            devices=self.device_manager.devices, task_data=preset, parent=self
        )
        if dlg.exec_() == dlg.Accepted:
            created = dlg.get_tasks_list()
            for data in created:
                data["id"] = str(uuid.uuid4())[:8]
                data["enabled"] = True
                data["status"] = "Sẵn sàng"
                data["result"] = "—"
                self.tasks.append(data)
            self._save_tasks()
            self.refresh_tasks_table()
            self.switch_screen(1)

    def import_accounts_from_txt(self):
        """Nhập hàng loạt tài khoản từ file .txt phân tách bằng dấu | (Email|Tên hiển thị|Mật khẩu|SĐT|Ghi chú)."""
        fpath, _ = QFileDialog.getOpenFileName(
            self,
            "Chọn file TXT danh sách tài khoản (Email|Tên hiển thị|Mật khẩu|SĐT|Ghi chú)",
            "",
            "Text Files (*.txt *.csv);;All Files (*)",
        )
        if not fpath:
            return
        try:
            raw_text = Path(fpath).read_text(encoding="utf-8-sig")
        except Exception:
            raw_text = Path(fpath).read_text(encoding="utf-8", errors="ignore")

        added, updated, skipped = 0, 0, 0
        existing_map = {a.username.strip().lower(): a for a in self.account_manager.accounts}
        for line in raw_text.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            parts = [p.strip() for p in s.split("|")]
            email = parts[0] if len(parts) > 0 else ""
            if not email or "@" not in email:
                skipped += 1
                continue
            display_name = parts[1] if len(parts) > 1 and parts[1] else email.split("@")[0]
            password = parts[2] if len(parts) > 2 else ""
            phone = parts[3] if len(parts) > 3 else ""
            note = parts[4] if len(parts) > 4 else ""

            key = email.lower()
            if key in existing_map:
                acc = existing_map[key]
                acc.display_name = display_name
                if password:
                    acc.password = password
                if note:
                    acc.note = note
                if phone:
                    acc.extra = acc.extra or {}
                    bp = acc.extra.get("booker_profile") or {}
                    bp["phone"] = phone
                    acc.extra["booker_profile"] = bp
                updated += 1
            else:
                acc = self.account_manager.add_account(
                    username=email,
                    password=password,
                    display_name=display_name,
                    note=note,
                )
                if phone:
                    acc.extra = acc.extra or {}
                    acc.extra["booker_profile"] = {"phone": phone}
                existing_map[key] = acc
                added += 1

        self.account_manager.save()
        self.refresh_accounts_table()
        msg = f"Đã nhập TXT thành công: +{added} tài khoản mới, cập nhật {updated} tài khoản"
        if skipped:
            msg += f" (bỏ qua {skipped} dòng không hợp lệ)"
        self._append_log_ui(f"📥 {msg}.", "SUCCESS")
        QMessageBox.information(self, "Nhập tài khoản TXT", msg)

    def add_account_dialog(self):
        dlg = AccountDialog(default_profile=self._default_booker_dict(), parent=self)
        if dlg.exec_() == dlg.Accepted:
            d = dlg.get_data()
            self.account_manager.add_account(
                username=d["username"],
                password=d["password"],
                display_name=d["display_name"],
                note=d["note"],
                villa_owner_id=d["villa_owner_id"],
                booker_profile=d.get("booker_profile"),
                imap_config=d.get("imap_config"),
            )
            self.refresh_accounts_table()
            self.refresh_tasks_table()
            self._append_log_ui(f"Đã thêm tài khoản {d['username']}.", "SUCCESS")

    def edit_selected_account_dialog(self):
        row = self.tbl_accounts.currentRow()
        if row < 0 or row >= len(self.account_manager.accounts):
            show_modern_alert(self, "Chọn tài khoản", "Vui lòng chọn 1 tài khoản để chỉnh sửa.")
            return
        acc = self.account_manager.accounts[row]
        dlg = AccountDialog(account_data=acc.to_dict(), default_profile=self._default_booker_dict(), parent=self)
        if dlg.exec_() == dlg.Accepted:
            d = dlg.get_data()
            self.account_manager.add_account(
                username=d["username"],
                password=d["password"],
                display_name=d["display_name"],
                note=d["note"],
                villa_owner_id=d["villa_owner_id"],
                booker_profile=d.get("booker_profile"),
                imap_config=d.get("imap_config"),
            )
            self.refresh_accounts_table()
            self.refresh_tasks_table()
            self._append_log_ui(f"Đã cập nhật cấu hình tài khoản {d['username']}.", "SUCCESS")

    def test_selected_account_imap(self):
        """Kiểm tra kết nối IMAP & App Password 16 ký tự cho tài khoản đang chọn (hoặc tất cả tài khoản đã cấu hình)."""
        row = self.tbl_accounts.currentRow()
        if 0 <= row < len(self.account_manager.accounts):
            targets = [self.account_manager.accounts[row]]
        else:
            targets = [
                a for a in self.account_manager.accounts
                if isinstance((a.extra or {}).get("imap_config"), dict)
                and (a.extra or {})["imap_config"].get("email")
                and (a.extra or {})["imap_config"].get("app_password")
            ]
        if not targets:
            show_modern_alert(
                self,
                "Chưa có App Pass",
                "Hãy nhấp đúp vào tài khoản để điền Email IMAP + App Password 16 ký tự trước khi kiểm tra.",
            )
            return

        def _work():
            from core.otp_reader import test_imap_connection
            for acc in targets:
                cfg = (acc.extra or {}).get("imap_config") if isinstance((acc.extra or {}).get("imap_config"), dict) else {}
                em = str(cfg.get("email") or "").strip()
                pw = str(cfg.get("app_password") or "").strip()
                host = str(cfg.get("host") or "").strip()
                port = int(cfg.get("port", 993) or 993)
                if not em or not pw:
                    self._cb_log(f"⚠ [{acc.username}] Chưa điền đủ Email IMAP / App Password.", "WARN")
                    continue
                ok, msg = test_imap_connection(em, pw, host, port)
                if acc.extra is None:
                    acc.extra = {}
                acc.extra["imap_status"] = "ok" if ok else "error"
                acc.extra["imap_detail"] = f"{msg} ({datetime.now().strftime('%H:%M:%S')})"
                self._cb_log(
                    f"{'✔' if ok else '✖'} [IMAP {acc.username}] {msg}",
                    "SUCCESS" if ok else "ERROR",
                )
            self.account_manager.save()
            QTimer.singleShot(0, self.refresh_accounts_table)

        threading.Thread(target=_work, daemon=True).start()

    def login_selected_account(self):
        row = self.tbl_accounts.currentRow()
        if row < 0 or row >= len(self.account_manager.accounts):
            show_modern_alert(self, "Chọn tài khoản", "Vui lòng chọn 1 tài khoản trong bảng.")
            return
        acc = self.account_manager.accounts[row]
        self._append_log_ui(f"Đang đăng nhập {acc.username}...", "INFO")

        def _worker():
            ok = self.account_manager.login_account(acc, self.auth_service, self.owner_service)
            if ok:
                self.account_manager.set_active_account(acc.username)
                self.http_client.set_tokens(acc.token, acc.vin3s_token or None)
            self._cb_log(f"[Login {acc.username}] {acc.status}", "SUCCESS" if ok else "ERROR")
            self.sig_accounts_changed.emit()

        threading.Thread(target=_worker, daemon=True).start()

    def scan_account_points(self):
        """Quét số điểm Villa Owner (Point) cho tài khoản đang chọn (hoặc tất cả tài khoản có token)."""
        row = self.tbl_accounts.currentRow()
        if 0 <= row < len(self.account_manager.accounts):
            targets = [self.account_manager.accounts[row]]
        else:
            targets = [a for a in self.account_manager.accounts if a.token]
        if not targets:
            show_modern_alert(self, "Chưa có Token", "Chưa có tài khoản nào có token để quét điểm. Hãy đăng nhập trước.")
            return

        self._append_log_ui(f"Đang quét điểm Villa Owner (Point) cho {len(targets)} tài khoản...", "INFO")

        def _worker():
            for acc in targets:
                if not acc.token:
                    self._cb_log(f"[Point] {acc.username}: chưa có token, bỏ qua.", "WARN")
                    continue
                self.http_client.set_tokens(acc.token, acc.vin3s_token or None)
                owners = self.owner_service.fetch_owners()
                summary = VillaOwnerService.extract_points_from_owners(owners)
                acc.extra["points"] = summary["total_points"]
                acc.extra["owner_count"] = summary["owner_count"]
                if owners and not acc.villa_owner_id:
                    oid = self.owner_service.select_smart_owner_2026()
                    if oid:
                        acc.villa_owner_id = oid
                self._cb_log(
                    f"[Point] {acc.username}: {summary['total_points']} điểm ({summary['owner_count']} Villa Owner).",
                    "SUCCESS" if summary["owner_count"] > 0 else "WARN",
                )
            self.account_manager.save_accounts()
            self.sig_accounts_changed.emit()

        threading.Thread(target=_worker, daemon=True).start()

    def delete_selected_account(self):
        row = self.tbl_accounts.currentRow()
        if row < 0 or row >= len(self.account_manager.accounts):
            return
        acc = self.account_manager.accounts[row]
        if show_modern_confirm(self, "Xóa tài khoản", f"Xóa tài khoản {acc.username}?"):
            self.account_manager.remove_account(acc.username)
            self.refresh_accounts_table()

    def scan_adb_devices(self):
        def _run():
            devs = self.device_manager.scan_adb_devices()
            self._cb_log(f"[ADB] Phát hiện {len(devs)} thiết bị kết nối.", "SUCCESS" if devs else "INFO")
        threading.Thread(target=_run, daemon=True).start()
        QTimer.singleShot(1200, self.refresh_devices_table)

    def clear_history(self):
        if show_modern_confirm(self, "Xóa lịch sử", "Xóa toàn bộ lịch sử đặt phòng?"):
            self.history_manager.clear_all()
            self.refresh_history_table()

    def save_default_settings(self):
        self.app_settings.update({
            "points_per_room_night": int(self.set_points_per_night.value()),
            "scan_interval": float(self.set_interval.value()),
            "max_workers": int(self.set_workers.value()),
            "ultra_fast": bool(self.set_ultra_fast.isChecked()),
            "captcha_provider": self.set_captcha_provider.currentText(),
            "captcha_api_key": self.set_captcha_key.text().strip(),
            "bridge_server_url": self.set_bridge_url.text().strip() or BRIDGE_SERVER_URL,
            "iphone_radar_mode": bool(self.set_iphone_radar.isChecked()),
            "alert_sound": bool(self.set_alert_sound.isChecked()),
            "telegram_bot_token": self.set_tg_token.text().strip(),
            "telegram_chat_id": self.set_tg_chat.text().strip(),
            "imap_otp": {
                "enabled": bool(self.set_imap_auto.isChecked()),
                "email": self.set_imap_email.text().strip(),
                "app_password": self.set_imap_pass.text().strip(),
                "host": self.set_imap_host.text().strip() or "imap.gmail.com",
                "port": int(self.set_imap_port.value()),
                "timeout": int(self.set_imap_timeout.value()),
            },
        })
        SettingsManager.save_settings(self.app_settings)
        self.booking_service.captcha_service.reload_config()
        radar_lbl = "BẬT" if self.set_iphone_radar.isChecked() else "TẮT"
        self._append_log_ui(
            f"Đã lưu cấu hình ({self.set_points_per_night.value()} điểm/phòng/đêm | Radar iPhone: {radar_lbl}).",
            "SUCCESS",
        )
        show_modern_alert(self, "Đã lưu", "Đã lưu cấu hình hệ thống thành công.")

    # =========================================================================
    # LIVE CLOCK, BRIDGE MONITOR & CONSOLE LOG
    # =========================================================================
    def _update_live_clock(self):
        if hasattr(self, "lbl_live_clock"):
            now = net_clock.now_vn()
            self.lbl_live_clock.setText(now.strftime("%Y-%m-%d   %H:%M:%S"))

    def _sync_netclock_async(self):
        def _run():
            try:
                net_clock.sync()
                self._cb_log("Đã đồng bộ đồng hồ NetClock (VN Time).", "INFO")
            except Exception as e:
                self._cb_log(f"Đồng bộ NetClock fallback local: {e}", "WARN")
        threading.Thread(target=_run, daemon=True).start()
        self.lbl_server_sync.setText("🕒 Giờ Server (VN): Đã đồng bộ")

    def _check_bridge_async(self):
        def _run():
            try:
                rd = requests.get(f"{BRIDGE_SERVER_URL}/devices?fresh=1", timeout=6)
                if rd.status_code == 200:
                    label = "Cloud Vercel" if BRIDGE_SERVER_URL.startswith("https://") else self._get_lan_bridge_url()
                    self.sig_bridge_status.emit(True, f"🔌 Server Relay: Online ({label})")
                    payload_j = rd.json()
                    b_devs = payload_j.get("devices", [])
                    b_exts = payload_j.get("extensions", [])
                    if isinstance(b_devs, list):
                        try:
                            from core.license_manager import load_license
                            my_key = str((load_license() or {}).get("key") or "").strip().upper()
                        except Exception:
                            my_key = ""
                        if my_key:
                            b_devs = [
                                d for d in b_devs
                                if isinstance(d, dict) and str(d.get("license_key") or "").strip().upper() == my_key
                            ]
                            b_exts = [
                                e for e in (b_exts if isinstance(b_exts, list) else [])
                                if isinstance(e, dict) and str(e.get("license_key") or "").strip().upper() == my_key
                            ]
                        self._online_extensions = b_exts if isinstance(b_exts, list) else []
                        for ext in self._online_extensions:
                            eid = str(ext.get("ext_id") or "")
                            esig = (ext.get("email"), ext.get("has_mail_tab"))
                            if eid and self._seen_live_extensions.get(eid) != esig:
                                self._seen_live_extensions[eid] = esig
                                tab_txt = "Tab Gmail đang mở" if ext.get("has_mail_tab") else "Tự mở tab khi có OTP"
                                self._cb_log(
                                    f"🌐 [EXT ONLINE] Chrome Extension khớp Key: <b>{ext.get('email') or '(tự nhận)'}</b> ({tab_txt})",
                                    "SUCCESS",
                                )
                        self.sig_live_devices.emit(b_devs)
                    return
            except Exception:
                pass
            self.sig_bridge_status.emit(False, "🔌 Server Relay: Đang kết nối lại...")
        threading.Thread(target=_run, daemon=True).start()

    def _on_live_devices_synced(self, raw_devices: List[Dict[str, Any]]):
        """Chỉ hiển thị thiết bị thật thuộc đúng License Key đang kích hoạt (tránh lẫn máy của Key khác)."""
        from models.device import DeviceItem
        changed = False
        ordered: List[DeviceItem] = []

        for raw in raw_devices:
            if not isinstance(raw, dict) or not raw.get("device_id"):
                continue
            dev = DeviceItem.from_dict(raw)
            ordered.append(dev)
            sig = (dev.display_app_name, dev.installed_app_count, dev.status)
            prev = self._seen_live_devices.get(dev.device_id)
            if prev != sig:
                self._seen_live_devices[dev.device_id] = sig
                changed = True
                if dev.status == "Online":
                    self._append_log_ui(
                        f"📱 [BRIDGE LIVE] {dev.device_id} ({dev.device_name}) kết nối — "
                        f"App: <b>{dev.display_app_name} · 1 luồng</b> (IP: {dev.proxy_ip})",
                        "SUCCESS",
                    )

            # MyVinpearl 6.2.4: phát hiện điện thoại đang chờ mã OTP 6 số -> tự đọc Gmail/IMAP hoặc bật popup nhập tay
            otp_req = raw.get("otp_request")
            if isinstance(otp_req, dict) and otp_req.get("request_id"):
                req_key = f"{otp_req['request_id']}:{otp_req.get('stage', 'waiting')}"
                if req_key not in self._handled_otp_requests:
                    self._handled_otp_requests.add(req_key)
                    self._handle_device_otp_request(dev.device_id, otp_req)

            # Hiển thị mã OTP vừa được Extension / IMAP bắn thẳng xuống điện thoại lên Live Log của Tool PC
            last_otp = raw.get("last_otp")
            if isinstance(last_otp, dict) and last_otp.get("otp_code"):
                otp_sig = f"last:{dev.device_id}:{last_otp.get('request_id')}:{last_otp.get('submitted_at')}"
                if otp_sig not in self._handled_otp_requests:
                    self._handled_otp_requests.add(otp_sig)
                    src_lbl = "Chrome Extension" if "extension" in str(last_otp.get("source", "")).lower() else str(last_otp.get("source") or "IMAP").upper()
                    self._append_log_ui(
                        f"🔑 [OTP LIVE → <b>{dev.device_id}</b>] Đã nhận & bắn mã <b>{last_otp['otp_code']}</b> (nguồn: {src_lbl}) xuống điện thoại!",
                        "SUCCESS",
                    )

            # Báo cáo tiến độ & kết quả đặt phòng thật từ App điện thoại (booking_done / prepared_ready / error)
            last_rep = raw.get("last_report")
            if isinstance(last_rep, dict) and last_rep.get("status"):
                rep_sig = f"rep:{dev.device_id}:{last_rep.get('status')}:{last_rep.get('reported_at')}"
                if rep_sig not in self._handled_otp_requests:
                    self._handled_otp_requests.add(rep_sig)
                    rst = str(last_rep.get("status") or "")
                    rhotel = str(last_rep.get("hotel_name") or "")
                    rcode = str(last_rep.get("booking_code") or "")
                    rmsg = str(last_rep.get("message") or "")
                    if rst == "booking_done":
                        code_txt = f" · Mã đặt chỗ: <b>{rcode}</b>" if rcode else ""
                        self._append_log_ui(
                            f"🎉 [HOÀN THÀNH → <b>{dev.device_id}</b>] Đặt phòng THÀNH CÔNG tại <b>{rhotel or 'MyVinpearl'}</b>{code_txt}!",
                            "SUCCESS",
                        )
                        self._update_task_status_for_device(dev.device_id, "✔ Hoàn thành", rcode or "Thành công")
                    elif rst == "prepared_ready":
                        self._append_log_ui(
                            f"⏸ [CHUẨN BỊ XONG → <b>{dev.device_id}</b>] Đã điền sẵn <b>{rhotel}</b> — chờ đúng giờ G tự bấm Tìm phòng!",
                            "INFO",
                        )
                        self._update_task_status_for_device(dev.device_id, "⏸ Sẵn sàng giờ G", rhotel)
                    elif rst == "otp_submitted":
                        self._append_log_ui(
                            f"⚡ [ĐÃ NHẬP OTP → <b>{dev.device_id}</b>] App đã bấm Xác nhận OTP — đang chờ mã đặt chỗ...",
                            "INFO",
                        )
                    elif rst in ("otp_locked", "otp_quota_exceeded", "otp_timeout", "otp_wrong_limit", "fail_cash_mode", "error"):
                        self._append_log_ui(
                            f"🛑 [DỪNG / LỖI → <b>{dev.device_id}</b>] {rst.upper()}: {rmsg or rhotel}",
                            "ERROR",
                        )
                        self._update_task_status_for_device(dev.device_id, f"✖ {rst}", rmsg or rhotel)

        # Sắp xếp máy Online lên trước
        ordered.sort(key=lambda d: (0 if d.status == "Online" else 1, d.device_id))
        prev_ids = [d.device_id for d in self.device_manager.devices]
        new_ids = [d.device_id for d in ordered]
        if changed or prev_ids != new_ids:
            self.device_manager.devices = ordered
            self.device_manager.save()
            self.refresh_devices_table()

    def _update_task_status_for_device(self, device_id: str, status_text: str, result_text: str = ""):
        updated = False
        for t in self.tasks:
            if str(t.get("device_id") or "") == device_id:
                t["status"] = status_text
                if result_text:
                    t["result"] = result_text
                updated = True
        if updated:
            self._save_tasks()
            self.refresh_tasks_table()
            self.refresh_overview_dashboard()

    def _on_bridge_status_ui(self, is_online: bool, text: str):
        self._bridge_is_online = is_online
        self.lbl_bridge.setText(text)
        if is_online:
            self.lbl_bridge.setStyleSheet("color: #34D399; font-weight: bold; font-size: 11px;")
        else:
            self.lbl_bridge.setStyleSheet("color: #94A3B8; font-size: 11px;")
        self.refresh_overview_dashboard()

    def _append_log_ui(self, message: str, level: str = "INFO"):
        lvl = level.upper()
        if lvl == "DEBUG" and not self.chk_dev_log.isChecked():
            return
        ts = datetime.now().strftime("%H:%M:%S")
        color_map = {
            "SUCCESS": ("#34D399", "✔"),
            "ERROR": ("#F87171", "✖"),
            "WARN": ("#FBBF24", "⚠"),
            "WARNING": ("#FBBF24", "⚠"),
            "INFO": ("#94A3B8", "ℹ"),
        }
        col, icon = color_map.get(lvl, ("#CBD5E1", "•"))
        html = f'<span style="color:{col};"><b>{icon}</b> [{ts}]</span> <span style="color:#E2E8F0;">{message}</span>'
        self.txt_console.append(html)
        if hasattr(self, "screen_overview"):
            self.screen_overview.append_log_html(html)
        if self.chk_autoscroll.isChecked():
            sb = self.txt_console.verticalScrollBar()
            sb.setValue(sb.maximum())

    # =========================================================================
    # GMAIL / IMAP OTP AUTO-READER & RELAY (MYVINPEARL 6.2.4)
    # =========================================================================
    def _test_global_imap_otp(self):
        from core.otp_reader import test_imap_connection
        addr = self.set_imap_email.text().strip()
        pwd = self.set_imap_pass.text().strip()
        host = self.set_imap_host.text().strip()
        port = int(self.set_imap_port.value())
        self._append_log_ui(f"Đang test kết nối IMAP ({addr or 'trống'} @ {host or 'auto'}:{port})...", "INFO")
        ok, msg = test_imap_connection(addr, pwd, host, port)
        self._append_log_ui(f"[IMAP Test] {msg}", "SUCCESS" if ok else "ERROR")
        show_modern_alert(self, "Kết quả Test IMAP" if ok else "Lỗi IMAP", msg)

    def _resolve_imap_credentials(self, account_email: str) -> Dict[str, Any]:
        """Ưu tiên IMAP riêng của tài khoản (khớp theo username HOẶC imap_config.email) -> fallback IMAP chung ở tab Cài đặt."""
        if account_email:
            needle = account_email.strip().lower()
            acc = next(
                (
                    a for a in self.account_manager.accounts
                    if a.username.strip().lower() == needle
                    or str(((a.extra or {}).get("imap_config") or {}).get("email") or "").strip().lower() == needle
                ),
                None,
            )
            if acc:
                acfg = dict((acc.extra or {}).get("imap_config") or {})
                if acfg.get("app_password"):
                    return {
                        "email": acfg.get("email") or acc.username,
                        "app_password": acfg.get("app_password", ""),
                        "host": acfg.get("host", ""),
                        "port": int(acfg.get("port", 993) or 993),
                        "timeout": int((self.app_settings.get("imap_otp") or {}).get("timeout", 60) or 60),
                        "source": f"TK {acc.username}",
                    }
        gcfg = dict(self.app_settings.get("imap_otp") or {})
        if gcfg.get("enabled", True) and gcfg.get("email") and gcfg.get("app_password"):
            return {
                "email": gcfg.get("email", ""),
                "app_password": gcfg.get("app_password", ""),
                "host": gcfg.get("host", "imap.gmail.com"),
                "port": int(gcfg.get("port", 993) or 993),
                "timeout": int(gcfg.get("timeout", 60) or 60),
                "source": "IMAP chung (Cài đặt)",
            }
        return {}

    def _start_direct_imap_otp_watch(self, device_id: str, account_email: str, since_ts: float):
        """
        Đọc OTP trực tiếp qua IMAP (Gmail/Yahoo App Password) ngay khi bấm Chạy.
        Dùng since_ts = thời điểm bấm Chạy để TUYỆT ĐỐI không bốc nhầm mã OTP cũ.
        """
        creds = self._resolve_imap_credentials(account_email)
        if not creds:
            self._cb_log(
                f"ℹ [IMAP] Chưa cấu hình App Password cho {account_email or device_id} — điền ở tab Tài khoản hoặc Cài đặt để tự đọc OTP.",
                "INFO",
            )
            return

        # Dừng luồng IMAP cũ của máy này (nếu còn đang chờ)
        prev_ev = self._active_imap_stops.get(device_id)
        if prev_ev is not None:
            prev_ev.set()
        stop_ev = threading.Event()
        self._active_imap_stops[device_id] = stop_ev

        req_id = f"imap_{device_id}_{int(since_ts)}"
        timeout_s = max(60, int(creds.get("timeout", 180) or 180))
        self._cb_log(
            f"📩 [IMAP LIVE] Đang canh hộp thư <b>{creds['email']}</b> ({creds['source']}) cho máy <b>{device_id}</b> (chỉ lấy thư mới sau {datetime.fromtimestamp(since_ts).strftime('%H:%M:%S')})...",
            "INFO",
        )

        def _worker():
            from core.otp_reader import MailOtpReader
            reader = MailOtpReader(
                email_addr=creds["email"],
                app_password=creds["app_password"],
                max_age_min=10,
                host=(creds.get("host") or None),
                port=int(creds.get("port", 993) or 993),
            )
            try:
                res = reader.wait_for_new(
                    since_ts=since_ts,
                    timeout_s=float(timeout_s),
                    interval_s=2.0,
                    stop_flag=stop_ev.is_set,
                )
            finally:
                reader.close()

            if stop_ev.is_set():
                return
            stop_ev.set()
            if res.get("ok") and res.get("otp"):
                code = str(res["otp"])
                ok = self._submit_otp_to_phone(device_id, code, req_id, source="imap")
                if ok:
                    self._cb_log(
                        f"🔑 [IMAP -> <b>{device_id}</b>] Bắt chuẩn OTP <b>{code}</b> ({res.get('folder')}, tuổi {res.get('age_s')}s) → đã bắn thẳng xuống điện thoại!",
                        "SUCCESS",
                    )
                else:
                    self._cb_log(f"✖ [IMAP -> {device_id}] Đọc được OTP {code} nhưng gửi lên Server thất bại.", "ERROR")
            else:
                err = res.get("error") or "TIMEOUT"
                detail = res.get("detail") or ""
                self._cb_log(f"⚠ [IMAP -> {device_id}] Không lấy được OTP ({err}{': ' + detail if detail else ''}).", "WARN")

        threading.Thread(target=_worker, daemon=True).start()

    def _submit_otp_to_phone(self, device_id: str, otp_code: str, request_id: str, source: str = "imap") -> bool:
        try:
            r = requests.post(
                f"{BRIDGE_SERVER_URL}/submit_otp",
                json={"device_id": device_id, "otp_code": otp_code, "request_id": request_id, "source": source},
                timeout=12,
            )
            return r.status_code == 200
        except Exception as e:
            self._cb_log(f"[OTP -> {device_id}] Lỗi bắn OTP lên Bridge: {e}", "ERROR")
            return False

    def _handle_device_otp_request(self, device_id: str, otp_req: Dict[str, Any]):
        req_id = str(otp_req.get("request_id") or "")
        stage = str(otp_req.get("stage") or "waiting").lower()
        hotel = str(otp_req.get("hotel_name") or "")
        acc_email = str(otp_req.get("account_email") or "")
        masked = str(otp_req.get("masked_email") or acc_email)
        created_at = float(otp_req.get("created_at") or 0.0)

        # Stage "armed": vừa bấm Chạy → đã kích hoạt Extension canh sẵn Gmail/Yahoo, PC chưa cần bật popup hay đọc IMAP sớm
        if stage == "armed":
            self._append_log_ui(
                f"📡 [OTP ARMED] Đã kích hoạt Chrome Extension canh sẵn OTP cho <b>{device_id}</b> ({masked or 'tự nhận tab'}).",
                "INFO",
            )
            return

        # Nếu luồng IMAP trực tiếp cho máy này đang chạy sẵn (từ lúc bấm Chạy) thì không tạo luồng trùng
        active_ev = self._active_imap_stops.get(device_id)
        if active_ev is not None and not active_ev.is_set():
            self._append_log_ui(
                f"📩 [OTP 6.2.4] Máy <b>{device_id}</b> đã vào màn OTP ({masked}) — luồng IMAP trực tiếp đang canh sẵn!",
                "INFO",
            )
            return

        creds = self._resolve_imap_credentials(acc_email)

        if not creds:
            self._append_log_ui(
                f"📩 [OTP 6.2.4] Máy <b>{device_id}</b> vào màn OTP ({masked}) — đang chờ Chrome Extension tự bắn OTP (30s)...",
                "INFO",
            )
            def _wait_extension_fallback():
                import time as _t
                _t.sleep(30)
                # Kiểm tra lại trên Server xem Extension đã bắn OTP xong chưa
                still_waiting = False
                try:
                    rd = requests.get(f"{BRIDGE_SERVER_URL}/devices?fresh=1", timeout=6)
                    if rd.status_code == 200:
                        for d in rd.json().get("devices", []):
                            if isinstance(d, dict) and str(d.get("device_id")) == device_id:
                                cur_req = d.get("otp_request")
                                if isinstance(cur_req, dict) and str(cur_req.get("request_id")) == req_id:
                                    still_waiting = True
                                break
                except Exception:
                    pass
                if still_waiting:
                    self.sig_otp_manual_prompt.emit({
                        "device_id": device_id,
                        "request_id": req_id,
                        "hotel_name": hotel,
                        "email_hint": masked,
                        "reason": "Sau 30s Chrome Extension chưa bắn OTP (và PC chưa cấu hình IMAP).",
                    })
            threading.Thread(target=_wait_extension_fallback, daemon=True).start()
            return

        self._append_log_ui(
            f"📩 [OTP 6.2.4] Máy <b>{device_id}</b> chờ OTP ({masked}) → đang tự đọc từ <b>{creds['email']}</b> ({creds['source']})...",
            "INFO",
        )

        def _worker():
            from core.otp_reader import poll_vinpearl_otp
            code, mid, note = poll_vinpearl_otp(
                email_addr=creds["email"],
                app_password=creds["app_password"],
                imap_host=creds.get("host", ""),
                imap_port=int(creds.get("port", 993)),
                timeout_seconds=int(creds.get("timeout", 60)),
                poll_interval=2.0,
                min_epoch=created_at,
                seen_message_ids=self._seen_otp_msg_ids,
            )
            if code:
                if mid:
                    self._seen_otp_msg_ids.add(mid)
                ok = self._submit_otp_to_phone(device_id, code, req_id)
                if ok:
                    self._cb_log(
                        f"🔑 [IMAP -> {device_id}] Đã đọc OTP ({len(code)} số) từ {creds['email']} và bắn xuống điện thoại!",
                        "SUCCESS",
                    )
                else:
                    self._cb_log(f"⚠ [IMAP -> {device_id}] Đọc được OTP nhưng gửi lên Bridge thất bại.", "ERROR")
            else:
                self._cb_log(f"⚠ [IMAP -> {device_id}] Không tự đọc được OTP ({note}) → mở hộp nhập tay.", "WARN")
                self.sig_otp_manual_prompt.emit({
                    "device_id": device_id,
                    "request_id": req_id,
                    "hotel_name": hotel,
                    "email_hint": masked,
                    "reason": note,
                })

        threading.Thread(target=_worker, daemon=True).start()

    def _show_manual_otp_dialog(self, info: Dict[str, Any]):
        dev_id = str(info.get("device_id") or "")
        req_id = str(info.get("request_id") or "")
        dlg = ManualOtpDialog(
            device_id=dev_id,
            hotel_name=str(info.get("hotel_name") or ""),
            email_hint=str(info.get("email_hint") or ""),
            reason=str(info.get("reason") or ""),
            parent=self,
        )
        if dlg.exec_() == dlg.Accepted:
            code = dlg.get_otp_code()
            if code:
                ok = self._submit_otp_to_phone(dev_id, code, req_id)
                self._append_log_ui(
                    f"🚀 [OTP thủ công -> {dev_id}] Đã bắn mã {len(code)} số xuống điện thoại!" if ok
                    else f"✖ [OTP thủ công -> {dev_id}] Lỗi gửi mã lên Bridge Server.",
                    "SUCCESS" if ok else "ERROR",
                )

    def closeEvent(self, event):
        if self.hunter.is_running:
            self.hunter.stop()
        SettingsManager.save_settings(self.app_settings)
        event.accept()

