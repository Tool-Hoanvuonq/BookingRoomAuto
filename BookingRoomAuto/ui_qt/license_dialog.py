# -*- coding: utf-8 -*-
"""
ui_qt.license_dialog - Cửa sổ Kích hoạt Bản quyền YUNO TECH (1 Key = 1 HWID + 1 IP)
"""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QCursor, QFont
from PyQt5.QtWidgets import (
    QApplication, QDialog, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QVBoxLayout,
)

from core.license_manager import (
    activate_license_online,
    get_hardware_id,
    get_local_ip,
)


class LicenseDialog(QDialog):
    """Hộp thoại bắt buộc nhập License Key trước khi vào Tool khi đã gắn Server Vercel."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("YUNO TECH — Kích hoạt bản quyền")
        self.setFixedSize(460, 310)
        self.setStyleSheet("""
            QDialog { background-color: #09090B; color: #FAFAFA; }
            QFrame#card { background-color: #111114; border: 1px solid #27272A; border-radius: 10px; }
            QLineEdit {
                background-color: #09090B; border: 1px solid #27272A; border-radius: 8px;
                color: #FAFAFA; font-family: Consolas; font-size: 13px; font-weight: bold; padding: 10px 12px;
            }
            QLineEdit:focus { border-color: #F97316; }
            QPushButton#btn_ok {
                background-color: #F97316; color: #09090B; border: none; border-radius: 8px;
                font-size: 13px; font-weight: 800; padding: 10px 16px;
            }
            QPushButton#btn_ok:hover { background-color: #FB923C; }
            QPushButton#btn_copy {
                background-color: #18181B; color: #E4E4E7; border: 1px solid #27272A; border-radius: 7px;
                font-size: 11.5px; font-weight: 600; padding: 6px 12px;
            }
        """)

        self.hwid = get_hardware_id()
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(12)

        lbl_t = QLabel("YUNO TECH — KÍCH HOẠT BẢN QUYỀN")
        lbl_t.setFont(QFont("Segoe UI", 13, QFont.Bold))
        lbl_t.setStyleSheet("color: #FAFAFA;")
        v.addWidget(lbl_t)

        lbl_sub = QLabel("1 Key cố định cho 1 máy tính (HWID) & 1 IP mạng.")
        lbl_sub.setStyleSheet("color: #A1A1AA; font-size: 11.5px;")
        v.addWidget(lbl_sub)

        card = QFrame()
        card.setObjectName("card")
        vc = QVBoxLayout(card)
        vc.setContentsMargins(12, 10, 12, 10)
        vc.setSpacing(6)
        h_hw = QHBoxLayout()
        lbl_hw = QLabel(f"HWID: {self.hwid}  ·  LAN: {get_local_ip()}")
        lbl_hw.setStyleSheet("color: #38BDF8; font-family: Consolas; font-size: 11px; border: none;")
        h_hw.addWidget(lbl_hw, 1)
        btn_cp = QPushButton("Copy HWID")
        btn_cp.setObjectName("btn_copy")
        btn_cp.setCursor(QCursor(Qt.PointingHandCursor))
        btn_cp.clicked.connect(lambda: QApplication.clipboard().setText(self.hwid))
        h_hw.addWidget(btn_cp)
        vc.addLayout(h_hw)
        v.addWidget(card)

        self.ed_key = QLineEdit()
        self.ed_key.setPlaceholderText("Nhập License Key (VD: YUNO-XXXX-XXXX-XXXX)...")
        self.ed_key.returnPressed.connect(self._on_activate)
        v.addWidget(self.ed_key)

        self.lbl_status = QLabel("")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setStyleSheet("color: #F87171; font-size: 11.5px;")
        v.addWidget(self.lbl_status)

        self.btn_act = QPushButton("KÍCH HOẠT & VÀO TOOL")
        self.btn_act.setObjectName("btn_ok")
        self.btn_act.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_act.clicked.connect(self._on_activate)
        v.addWidget(self.btn_act)

    def _on_activate(self):
        key_txt = self.ed_key.text().strip()
        if not key_txt:
            self.lbl_status.setText("Vui lòng nhập License Key.")
            return
        self.btn_act.setEnabled(False)
        self.btn_act.setText("Đang kiểm tra Key...")
        self.lbl_status.setStyleSheet("color: #38BDF8; font-size: 11.5px;")
        self.lbl_status.setText("Đang xác thực với máy chủ YUNO...")
        QApplication.processEvents()
        ok, msg = activate_license_online(key_txt)
        if ok:
            self.accept()
            return
        self.btn_act.setEnabled(True)
        self.btn_act.setText("KÍCH HOẠT & VÀO TOOL")
        self.lbl_status.setStyleSheet("color: #F87171; font-size: 11.5px;")
        self.lbl_status.setText(f"✖ {msg}")

