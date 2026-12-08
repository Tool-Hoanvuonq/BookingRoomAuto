# -*- coding: utf-8 -*-
"""
ui_qt.update_dialog - Frameless Dark-Themed Auto-Update Dialog (đồng bộ phong cách Yuno OrderFast Pro)
Hiển thị version hiện tại -> bản mới, changelog, tiến trình tải thời gian thực và tự động cài đặt.
"""

import os
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QTextEdit, QProgressBar, QFrame,
    QMessageBox, QGraphicsDropShadowEffect,
)
from PyQt5.QtCore import Qt, QPoint
from PyQt5.QtGui import QFont, QCursor, QColor

from ui_qt.theme import THEME_STYLE, APP_NAME
from core.updater import (
    CURRENT_VERSION, CheckUpdateThread,
    DownloadUpdateThread, launch_installer_and_exit,
)


class UpdateDialog(QDialog):
    """Cửa sổ thông báo & cập nhật phần mềm tự động chuẩn dark theme - Frameless đồng bộ."""

    def __init__(self, parent=None, update_info=None):
        super().__init__(parent)
        self.parent_window = parent
        self.update_info = update_info or {}
        self.download_thread = None
        self.check_thread = None
        self.downloaded_file = None
        self._drag_pos = QPoint()

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setMinimumSize(580, 620)
        self.resize(600, 640)
        self.setStyleSheet(THEME_STYLE)

        self.init_ui()
        if not self.update_info:
            self.start_check()
        else:
            self.render_info(self.update_info)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and hasattr(self, "_drag_pos"):
            self.move(event.globalPos() - self._drag_pos)
            event.accept()

    def log(self, msg: str, level: str = "INFO"):
        if self.parent_window and hasattr(self.parent_window, "_append_log_ui"):
            self.parent_window._append_log_ui(f"[Updater] {msg}", level)

    def init_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 10, 10, 10)

        bg = QFrame()
        bg.setObjectName("update_dialog_bg")
        bg.setStyleSheet(THEME_STYLE + """
            #update_dialog_bg {
                background-color: #171717;
                border: 1px solid #2E2E2E;
                border-radius: 14px;
            }
            #btn_close_dlg {
                background: transparent;
                border: none;
                color: #94A3B8;
                font-size: 16px;
                font-weight: bold;
                border-radius: 6px;
                padding: 4px 10px;
            }
            #btn_close_dlg:hover {
                background-color: #EF4444;
                color: #FFFFFF;
            }
        """)

        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(24)
        shadow.setColor(QColor(0, 0, 0, 180))
        shadow.setOffset(0, 4)
        bg.setGraphicsEffect(shadow)

        v_main = QVBoxLayout(bg)
        v_main.setContentsMargins(22, 14, 22, 18)
        v_main.setSpacing(12)

        # ── 1. Custom Frameless Title Bar ────────────────────────
        top_bar = QHBoxLayout()
        lbl_top = QLabel(f"🚀  Cập Nhật Phiên Bản - {APP_NAME}")
        lbl_top.setFont(QFont("Segoe UI", 12, QFont.Bold))
        lbl_top.setStyleSheet("color: #FFFFFF; font-weight: bold; background: transparent; border: none;")
        top_bar.addWidget(lbl_top)
        top_bar.addStretch()

        self.btn_close_top = QPushButton("✕")
        self.btn_close_top.setObjectName("btn_close_dlg")
        self.btn_close_top.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_close_top.clicked.connect(self.reject)
        top_bar.addWidget(self.btn_close_top)
        v_main.addLayout(top_bar)

        # ── 2. Header ────────────────────────────────────────────
        h_hdr = QHBoxLayout()
        lbl_icon = QLabel("🚀")
        lbl_icon.setFont(QFont("Segoe UI Emoji", 24))
        lbl_icon.setStyleSheet("background: transparent; border: none;")
        h_hdr.addWidget(lbl_icon)

        v_titles = QVBoxLayout()
        v_titles.setSpacing(2)
        lbl_title = QLabel("Cập Nhật Phần Mềm Tự Động")
        lbl_title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        lbl_title.setStyleSheet("color: #FFFFFF; background: transparent; border: none;")
        v_titles.addWidget(lbl_title)

        self.lbl_subtitle = QLabel("Đang kiểm tra bản cập nhật mới từ máy chủ...")
        self.lbl_subtitle.setFont(QFont("Segoe UI", 12))
        self.lbl_subtitle.setStyleSheet("color: #94A3B8; background: transparent; border: none;")
        v_titles.addWidget(self.lbl_subtitle)
        h_hdr.addLayout(v_titles)
        h_hdr.addStretch()
        v_main.addLayout(h_hdr)

        # ── 3. Info Card (Version Badge) ─────────────────────────
        self.card_info = QFrame()
        self.card_info.setStyleSheet("""
            QFrame {
                background-color: #1F1F1F;
                border: 1px solid #2E2E2E;
                border-radius: 10px;
                padding: 8px;
            }
        """)
        h_ver = QHBoxLayout(self.card_info)
        h_ver.setContentsMargins(14, 8, 14, 8)

        v_v1 = QVBoxLayout()
        lbl_cur_title = QLabel("Phiên bản hiện tại:")
        lbl_cur_title.setStyleSheet("color: #64748B; font-size: 11px; font-weight: 600; background: transparent; border: none;")
        self.lbl_cur_ver = QLabel(f"v{CURRENT_VERSION}")
        self.lbl_cur_ver.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.lbl_cur_ver.setStyleSheet("color: #E2E8F0; background: transparent; border: none;")
        v_v1.addWidget(lbl_cur_title)
        v_v1.addWidget(self.lbl_cur_ver)
        h_ver.addLayout(v_v1)

        lbl_arrow = QLabel("➔")
        lbl_arrow.setFont(QFont("Segoe UI", 16, QFont.Bold))
        lbl_arrow.setStyleSheet("color: #38BDF8; padding: 0 10px; background: transparent; border: none;")
        h_ver.addWidget(lbl_arrow)

        v_v2 = QVBoxLayout()
        lbl_new_title = QLabel("Bản mới phát hành:")
        lbl_new_title.setStyleSheet("color: #64748B; font-size: 11px; font-weight: 600; background: transparent; border: none;")
        self.lbl_new_ver = QLabel("Đang tải...")
        self.lbl_new_ver.setFont(QFont("Segoe UI", 13, QFont.Bold))
        self.lbl_new_ver.setStyleSheet("color: #34D399; background: transparent; border: none;")
        v_v2.addWidget(lbl_new_title)
        v_v2.addWidget(self.lbl_new_ver)
        h_ver.addLayout(v_v2)

        h_ver.addStretch()

        self.badge_status = QLabel("● Đang kiểm tra")
        self.badge_status.setStyleSheet("""
            background-color: #1E293B;
            border: 1px solid #334155;
            color: #94A3B8;
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 11px;
            font-weight: bold;
        """)
        h_ver.addWidget(self.badge_status)
        v_main.addWidget(self.card_info)

        # ── 4. Changelog Box ─────────────────────────────────────
        lbl_cl_title = QLabel("📋 Những điểm mới trong bản cập nhật:")
        lbl_cl_title.setFont(QFont("Segoe UI", 12, QFont.Bold))
        lbl_cl_title.setStyleSheet("color: #F1F5F9; background: transparent; border: none;")
        v_main.addWidget(lbl_cl_title)

        self.txt_changelog = QTextEdit()
        self.txt_changelog.setReadOnly(True)
        self.txt_changelog.setStyleSheet("""
            QTextEdit {
                background-color: #171717;
                border: 1px solid #262626;
                border-radius: 8px;
                padding: 10px;
                color: #CBD5E1;
                font-size: 12px;
                line-height: 1.5;
            }
        """)
        self.txt_changelog.setPlaceholderText("Đang tải thông tin nhật ký thay đổi...")
        v_main.addWidget(self.txt_changelog, 1)

        # ── 5. Progress Bar & Detail Label ───────────────────────
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                background-color: #262626;
                border: none;
                border-radius: 4px;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563EB, stop:1 #38BDF8);
                border-radius: 4px;
            }
        """)
        self.progress_bar.hide()
        v_main.addWidget(self.progress_bar)

        self.lbl_progress_detail = QLabel("")
        self.lbl_progress_detail.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 600; background: transparent; border: none;")
        self.lbl_progress_detail.hide()
        v_main.addWidget(self.lbl_progress_detail)

        # ── 6. Action Buttons ────────────────────────────────────
        h_btn = QHBoxLayout()
        h_btn.setSpacing(10)

        self.btn_check_again = QPushButton("🔄 Kiểm tra lại")
        self.btn_check_again.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_check_again.setStyleSheet("""
            QPushButton {
                background-color: #262626;
                border: 1px solid #3F3F46;
                color: #E2E8F0;
                font-weight: 600;
                padding: 7px 14px;
                border-radius: 7px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3F3F46;
                color: #FFFFFF;
            }
        """)
        self.btn_check_again.clicked.connect(self.start_check)
        h_btn.addWidget(self.btn_check_again)

        h_btn.addStretch()

        self.btn_close = QPushButton("Đóng")
        self.btn_close.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_close.setStyleSheet("""
            QPushButton {
                background-color: #27272A;
                border: 1px solid #3F3F46;
                color: #E4E4E7;
                font-weight: 600;
                padding: 7px 16px;
                border-radius: 7px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3F3F46;
            }
        """)
        self.btn_close.clicked.connect(self.reject)
        h_btn.addWidget(self.btn_close)

        self.btn_download = QPushButton("⚡ Tải & Cập Nhật Tự Động")
        self.btn_download.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_download.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2563EB, stop:1 #1D4ED8);
                border: 1px solid #3B82F6;
                color: #FFFFFF;
                font-weight: bold;
                padding: 8px 20px;
                border-radius: 7px;
                font-size: 13px;
            }
            QPushButton:hover {
                background: #1D4ED8;
                border-color: #60A5FA;
            }
            QPushButton:disabled {
                background: #1E3A8A;
                border-color: #2563EB;
                color: #CBD5E1;
            }
        """)
        self.btn_download.clicked.connect(self.start_download)
        self.btn_download.setEnabled(False)
        h_btn.addWidget(self.btn_download)

        v_main.addLayout(h_btn)
        outer.addWidget(bg)

    def start_check(self):
        self.lbl_subtitle.setText("Đang kiểm tra bản cập nhật mới từ máy chủ...")
        self.lbl_new_ver.setText("Đang tải...")
        self.badge_status.setText("● Đang kiểm tra")
        self.badge_status.setStyleSheet(
            "background-color: #1E293B; border: 1px solid #334155; color: #94A3B8; "
            "padding: 6px 14px; border-radius: 6px; font-size: 11px; font-weight: bold;"
        )
        self.btn_download.setEnabled(False)
        self.btn_download.setText("⚡ Tải Cập Nhật Tự Động")
        self.txt_changelog.clear()
        self.log("Đang kết nối máy chủ kiểm tra phiên bản mới...")

        self.check_thread = CheckUpdateThread(parent=self)
        self.check_thread.result_signal.connect(self.on_check_result)
        self.check_thread.start()

    def on_check_result(self, res: dict):
        self.update_info = res
        self.render_info(res)

    def render_info(self, res: dict):
        if res.get("blocked"):
            self.lbl_subtitle.setText("Key của bạn đã bị Quản trị viên (Hoanvuonq) chặn cập nhật.")
            self.badge_status.setText("● Bị Chặn Update")
            self.badge_status.setStyleSheet(
                "background-color: #450A0A; border: 1px solid #DC2626; color: #F87171; "
                "padding: 6px 14px; border-radius: 6px; font-size: 11px; font-weight: bold;"
            )
            self.btn_download.setEnabled(False)
            self.btn_download.setText("🚫 Bị Khóa Cập Nhật")
            self.txt_changelog.setPlainText(
                "Quyền tải cập nhật phiên bản mới đã bị giới hạn cho Key này bởi Admin: Hoanvuonq.\n"
                "Vui lòng liên hệ Admin nếu bạn cần nâng cấp phiên bản mới."
            )
            self.log("Key bản quyền chưa được cấp quyền cập nhật phiên bản mới.", "WARN")
            return

        if not res.get("success", True):
            err = res.get("error") or "Không thể kết nối máy chủ cập nhật."
            self.lbl_subtitle.setText("Không kiểm tra được máy chủ cập nhật.")
            self.lbl_new_ver.setText(f"v{CURRENT_VERSION}")
            self.badge_status.setText("● Lỗi kết nối")
            self.badge_status.setStyleSheet(
                "background-color: #451A03; border: 1px solid #D97706; color: #FBBF24; "
                "padding: 6px 14px; border-radius: 6px; font-size: 11px; font-weight: bold;"
            )
            self.txt_changelog.setPlainText(err)
            self.btn_download.setEnabled(False)
            self.btn_download.setText("⚠ Thử kiểm tra lại")
            return

        latest = res.get("latest_version", CURRENT_VERSION)
        has_update = bool(res.get("has_update", False))
        force_update = bool(res.get("force_update", False))
        changelog = res.get("changelog") or "Bản cập nhật tối ưu hiệu năng và sửa lỗi."

        self.lbl_new_ver.setText(f"v{latest}")
        self.txt_changelog.setPlainText(changelog)

        if has_update:
            self.lbl_subtitle.setText(f"Phát hiện phiên bản mới v{latest}! Sẵn sàng cập nhật tự động.")
            self.badge_status.setText("● Có bản mới")
            self.badge_status.setStyleSheet(
                "background-color: #064E3B; border: 1px solid #059669; color: #34D399; "
                "padding: 6px 14px; border-radius: 6px; font-size: 11px; font-weight: bold;"
            )
            self.btn_download.setEnabled(True)
            self.btn_download.setText("⚡ Tải & Cập Nhật Tự Động")
            if force_update:
                self.btn_close.hide()
                self.btn_close_top.hide()
            self.log(f"Phát hiện phiên bản mới: v{latest} (Bản hiện tại: v{CURRENT_VERSION}).")
        else:
            self.lbl_subtitle.setText("Bạn đang sử dụng phiên bản mới nhất. Không cần cập nhật.")
            self.badge_status.setText("● Mới nhất")
            self.badge_status.setStyleSheet(
                "background-color: #1E293B; border: 1px solid #334155; color: #38BDF8; "
                "padding: 6px 14px; border-radius: 6px; font-size: 11px; font-weight: bold;"
            )
            self.btn_download.setEnabled(False)
            self.btn_download.setText("✅ Đã Ở Bản Mới Nhất")
            self.log(f"Hệ thống đang ở phiên bản mới nhất: v{CURRENT_VERSION}.", "SUCCESS")

    def start_download(self):
        url = str(self.update_info.get("download_url") or self.update_info.get("windows_url") or "").strip()
        if not url:
            QMessageBox.warning(
                self,
                "Chưa có file cập nhật",
                "Máy chủ chưa cấu hình đường dẫn tải bản cập nhật.\nVui lòng thử lại sau hoặc liên hệ Admin: Hoanvuonq.",
            )
            return

        self.btn_download.setEnabled(False)
        self.btn_download.setText("⏳ Đang tải gói...")
        self.progress_bar.show()
        self.progress_bar.setValue(0)
        self.lbl_progress_detail.show()
        self.lbl_progress_detail.setText("Bắt đầu kết nối tải gói cập nhật...")
        self.log(f"Bắt đầu tải gói cập nhật v{self.update_info.get('latest_version')}...")

        self.download_thread = DownloadUpdateThread(url, parent=self)
        self.download_thread.progress_signal.connect(self.on_download_progress)
        self.download_thread.finished_signal.connect(self.on_download_finished)
        self.download_thread.start()

    def on_download_progress(self, percent: int, detail: str):
        self.progress_bar.setValue(percent)
        self.lbl_progress_detail.setText(detail)

    def on_download_finished(self, success: bool, result_path: str):
        if success:
            self.downloaded_file = result_path
            self.lbl_progress_detail.setText("✅ Đã tải xong! Đang cài đặt và khởi động lại...")
            self.btn_download.setText("🔄 Đang khởi động lại...")
            self.log(f"Đã tải xong gói cập nhật: {os.path.basename(result_path)}", "SUCCESS")

            QMessageBox.information(
                self,
                "Cập Nhật Hoàn Tất",
                "Đã tải thành công bản cập nhật mới!\nỨng dụng sẽ tự động đóng, giải nén và khởi động lại ngay bây giờ.",
            )
            launch_installer_and_exit(result_path)
        else:
            self.btn_download.setEnabled(True)
            self.btn_download.setText("⚡ Thử lại")
            self.lbl_progress_detail.setText(f"❌ {result_path}")
            self.log(f"Lỗi tải cập nhật: {result_path}", "ERROR")
            QMessageBox.warning(self, "Lỗi Tải Cập Nhật", result_path)
