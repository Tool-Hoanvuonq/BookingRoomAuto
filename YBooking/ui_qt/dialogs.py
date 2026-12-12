# -*- coding: utf-8 -*-
"""
ui_qt.dialogs - Modern PyQt5 Dialogs for BookingRoomAuto
- AccountDialog: Cấu hình đầy đủ Tài khoản + Villa Owner + Thông tin Người đặt (Booker) & Khách ở (Guest).
- BookingTaskDialog: Gọn nhẹ — chỉ chọn Tài khoản (tự kéo Booker/Owner từ tài khoản), đặt khung giờ, ngày, phòng & khách sạn.
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QGridLayout, QFormLayout,
    QLabel, QLineEdit, QPushButton, QCheckBox, QDateEdit, QTimeEdit,
    QDoubleSpinBox, QListWidget, QListWidgetItem, QMessageBox, QFrame,
    QScrollArea, QWidget
)
from PyQt5.QtCore import Qt, QDate, QTime, QSize
from PyQt5.QtGui import QCursor, QFont

from ui_qt.theme import NoWheelComboBox, NoWheelSpinBox, AnimatedToggle, BOOKING_COLUMNS
from ui_qt.icons import get_hotel_icon


def show_modern_alert(parent, title: str, message: str):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    box.setIcon(QMessageBox.Information)
    box.setStandardButtons(QMessageBox.Ok)
    box.exec_()


def show_modern_confirm(parent, title: str, message: str) -> bool:
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(message)
    box.setIcon(QMessageBox.Question)
    box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    box.setDefaultButton(QMessageBox.No)
    return box.exec_() == QMessageBox.Yes


class ColumnVisibilityDialog(QDialog):
    """Hộp thoại bật/tắt các cột hiển thị trên bảng tác vụ."""
    def __init__(self, hidden_cols: List[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Cấu hình cột hiển thị")
        self.setMinimumWidth(360)
        self.checkboxes: Dict[str, QCheckBox] = {}

        v = QVBoxLayout(self)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)

        lbl = QLabel("Chọn các cột muốn hiển thị trên bảng tác vụ:")
        lbl.setStyleSheet("color: #94A3B8; font-size: 12px;")
        v.addWidget(lbl)

        for name, _ in BOOKING_COLUMNS:
            if name in ("#", "✔"):
                continue
            chk = QCheckBox(name)
            chk.setChecked(name not in hidden_cols)
            self.checkboxes[name] = chk
            v.addWidget(chk)

        h_btn = QHBoxLayout()
        h_btn.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-dark")
        btn_cancel.setCursor(QCursor(Qt.PointingHandCursor))
        btn_cancel.clicked.connect(self.reject)
        h_btn.addWidget(btn_cancel)

        btn_ok = QPushButton("Áp dụng")
        btn_ok.setProperty("class", "btn-blue")
        btn_ok.setCursor(QCursor(Qt.PointingHandCursor))
        btn_ok.clicked.connect(self.accept)
        h_btn.addWidget(btn_ok)
        v.addLayout(h_btn)

    def get_hidden_columns(self) -> List[str]:
        return [name for name, chk in self.checkboxes.items() if not chk.isChecked()]


class AccountDialog(QDialog):
    """Hộp thoại thêm / sửa tài khoản Vinpearl kèm đầy đủ hồ sơ Người đặt (Booker) & Khách ở (Guest)."""
    def __init__(
        self,
        account_data: Optional[Dict[str, Any]] = None,
        default_profile: Optional[Dict[str, Any]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Sửa cấu hình tài khoản Vinpearl" if account_data else "Thêm tài khoản Vinpearl mới")
        self.resize(660, 680)
        data = account_data or {}
        bp = dict((data.get("extra") or {}).get("booker_profile") or {})
        imap_cfg = dict((data.get("extra") or {}).get("imap_config") or {})
        def_p = default_profile or {}

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 18)
        root.setSpacing(12)

        # --- Section 1: Thông tin đăng nhập ---
        lbl1 = QLabel("1. Thông tin đăng nhập & Chủ Villa")
        lbl1.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl1.setStyleSheet("color: #38BDF8;")
        root.addWidget(lbl1)

        g1 = QGridLayout()
        g1.setSpacing(10)

        self.ed_user = QLineEdit(data.get("username", ""))
        self.ed_user.setPlaceholderText("email@vinpearl.com")
        if data.get("username"):
            self.ed_user.setReadOnly(True)

        self.ed_pass = QLineEdit(data.get("password", ""))
        self.ed_pass.setEchoMode(QLineEdit.Password)
        self.ed_pass.setPlaceholderText("Mật khẩu đăng nhập")

        self.ed_name = QLineEdit(data.get("display_name", ""))
        self.ed_name.setPlaceholderText("Tên gợi nhớ (VD: Phạm Thị Hà Hải - PQ4)")

        self.ed_owner = QLineEdit(data.get("villa_owner_id", ""))
        self.ed_owner.setPlaceholderText("Để trống để tự lấy Villa Owner 2026 khi đăng nhập")

        self.ed_note = QLineEdit(data.get("note", ""))
        self.ed_note.setPlaceholderText("Ghi chú tài khoản")

        g1.addWidget(QLabel("Email / Tài khoản:"), 0, 0)
        g1.addWidget(self.ed_user, 0, 1)
        g1.addWidget(QLabel("Mật khẩu:"), 0, 2)
        g1.addWidget(self.ed_pass, 0, 3)

        g1.addWidget(QLabel("Tên hiển thị:"), 1, 0)
        g1.addWidget(self.ed_name, 1, 1)
        g1.addWidget(QLabel("Ghi chú:"), 1, 2)
        g1.addWidget(self.ed_note, 1, 3)

        g1.addWidget(QLabel("Villa Owner ID:"), 2, 0)
        g1.addWidget(self.ed_owner, 2, 1, 1, 3)
        root.addLayout(g1)

        # --- Section 2: Thông tin Người đặt (Booker) & Khách ở (Guest) ---
        lbl2 = QLabel("2. Hồ sơ Người đặt (Booker) & Khách lưu trú (Guest)")
        lbl2.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl2.setStyleSheet("color: #38BDF8;")
        root.addWidget(lbl2)

        lbl_hint = QLabel("API đăng nhập sẽ tự điền nếu server trả về; cấu hình tại đây để dùng tự động cho mọi tác vụ chọn tài khoản này.")
        lbl_hint.setWordWrap(True)
        lbl_hint.setStyleSheet("color: #94A3B8; font-size: 11.5px;")
        root.addWidget(lbl_hint)

        g2 = QGridLayout()
        g2.setSpacing(10)

        self.ed_bfn = QLineEdit(bp.get("first_name", def_p.get("first_name", "")))
        self.ed_bfn.setPlaceholderText("Tên (VD: Minh)")
        self.ed_bln = QLineEdit(bp.get("last_name", def_p.get("last_name", "")))
        self.ed_bln.setPlaceholderText("Họ (VD: Tran)")
        self.ed_bmail = QLineEdit(bp.get("email", data.get("username", def_p.get("email", ""))))
        self.ed_bmail.setPlaceholderText("Email nhận xác nhận booking")
        self.ed_bphone = QLineEdit(bp.get("phone", def_p.get("phone", "")))
        self.ed_bphone.setPlaceholderText("+8490...")

        g2.addWidget(QLabel("Tên người đặt:"), 0, 0)
        g2.addWidget(self.ed_bfn, 0, 1)
        g2.addWidget(QLabel("Họ người đặt:"), 0, 2)
        g2.addWidget(self.ed_bln, 0, 3)
        g2.addWidget(QLabel("Email người đặt:"), 1, 0)
        g2.addWidget(self.ed_bmail, 1, 1)
        g2.addWidget(QLabel("SĐT người đặt:"), 1, 2)
        g2.addWidget(self.ed_bphone, 1, 3)
        root.addLayout(g2)

        self.chk_same_guest = QCheckBox("Khách lưu trú (Guest) giống thông tin Người đặt")
        same_guest = bool(bp.get("same_as_booker", True))
        self.chk_same_guest.setChecked(same_guest)
        self.chk_same_guest.toggled.connect(self._toggle_guest_fields)
        root.addWidget(self.chk_same_guest)

        self.guest_box = QWidget()
        gg = QGridLayout(self.guest_box)
        gg.setContentsMargins(0, 0, 0, 0)
        gg.setSpacing(10)
        self.ed_gfn = QLineEdit(bp.get("guest_first_name", bp.get("first_name", "")))
        self.ed_gln = QLineEdit(bp.get("guest_last_name", bp.get("last_name", "")))
        self.ed_gmail = QLineEdit(bp.get("guest_email", bp.get("email", "")))
        self.ed_gphone = QLineEdit(bp.get("guest_phone", bp.get("phone", "")))

        gg.addWidget(QLabel("Tên khách ở:"), 0, 0)
        gg.addWidget(self.ed_gfn, 0, 1)
        gg.addWidget(QLabel("Họ khách ở:"), 0, 2)
        gg.addWidget(self.ed_gln, 0, 3)
        gg.addWidget(QLabel("Email khách ở:"), 1, 0)
        gg.addWidget(self.ed_gmail, 1, 1)
        gg.addWidget(QLabel("SĐT khách ở:"), 1, 2)
        gg.addWidget(self.ed_gphone, 1, 3)
        root.addWidget(self.guest_box)
        self._toggle_guest_fields(same_guest)

        # --- Section 3: Đọc OTP Email tự động (Gmail / Yahoo / IMAP) ---
        lbl3 = QLabel("3. Đọc OTP Email tự động (Gmail / Yahoo / IMAP — MyVinpearl 6.2.4)")
        lbl3.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl3.setStyleSheet("color: #F59E0B;")
        root.addWidget(lbl3)

        lbl3_hint = QLabel("Để trống nếu dùng Gmail/IMAP chung ở tab Cài đặt. Với Gmail/Yahoo, dùng Mật khẩu ứng dụng (App Password 16 ký tự).")
        lbl3_hint.setWordWrap(True)
        lbl3_hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
        root.addWidget(lbl3_hint)

        g3 = QGridLayout()
        g3.setSpacing(8)
        self.ed_imap_email = QLineEdit(imap_cfg.get("email", ""))
        self.ed_imap_email.setPlaceholderText("Email nhận OTP (để trống = dùng Email TK ở trên)")
        self.ed_imap_pass = QLineEdit(imap_cfg.get("app_password", ""))
        self.ed_imap_pass.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        self.ed_imap_pass.setPlaceholderText("App Password Gmail / Yahoo / IMAP")
        self.ed_imap_host = QLineEdit(imap_cfg.get("host", ""))
        self.ed_imap_host.setPlaceholderText("Tự nhận diện (imap.gmail.com / imap.mail.yahoo.com)")
        self.ed_imap_port = QLineEdit(str(imap_cfg.get("port", 993)))
        self.ed_imap_port.setFixedWidth(72)

        btn_test_imap = QPushButton("⚡ Test IMAP")
        btn_test_imap.setProperty("class", "btn-blue")
        btn_test_imap.setCursor(QCursor(Qt.PointingHandCursor))
        btn_test_imap.clicked.connect(self._on_test_imap)

        g3.addWidget(QLabel("Email IMAP:"), 0, 0)
        g3.addWidget(self.ed_imap_email, 0, 1)
        g3.addWidget(QLabel("App Password:"), 0, 2)
        g3.addWidget(self.ed_imap_pass, 0, 3)

        g3.addWidget(QLabel("IMAP Host:"), 1, 0)
        g3.addWidget(self.ed_imap_host, 1, 1)
        h_port = QHBoxLayout()
        h_port.addWidget(self.ed_imap_port)
        h_port.addWidget(btn_test_imap)
        h_port.addStretch()
        g3.addWidget(QLabel("Port:"), 1, 2)
        g3.addLayout(h_port, 1, 3)
        root.addLayout(g3)

        root.addStretch()

        h_btn = QHBoxLayout()
        h_btn.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-dark")
        btn_cancel.setCursor(QCursor(Qt.PointingHandCursor))
        btn_cancel.clicked.connect(self.reject)
        h_btn.addWidget(btn_cancel)

        btn_save = QPushButton("Lưu tài khoản")
        btn_save.setProperty("class", "btn-green")
        btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        btn_save.clicked.connect(self._on_save)
        h_btn.addWidget(btn_save)
        root.addLayout(h_btn)

    def _toggle_guest_fields(self, same: bool):
        self.guest_box.setVisible(not same)

    def _on_test_imap(self):
        from core.otp_reader import test_imap_connection
        addr = self.ed_imap_email.text().strip() or self.ed_user.text().strip()
        pwd = self.ed_imap_pass.text().strip()
        host = self.ed_imap_host.text().strip()
        try:
            port = int(self.ed_imap_port.text().strip() or "993")
        except ValueError:
            port = 993
        ok, msg = test_imap_connection(addr, pwd, host, port)
        show_modern_alert(self, "Kết quả Test IMAP" if ok else "Lỗi IMAP", msg)

    def _on_save(self):
        if not self.ed_user.text().strip():
            show_modern_alert(self, "Thiếu thông tin", "Vui lòng nhập Email / Tài khoản.")
            return
        self.accept()

    def get_data(self) -> Dict[str, Any]:
        same = bool(self.chk_same_guest.isChecked())
        bfn = self.ed_bfn.text().strip()
        bln = self.ed_bln.text().strip()
        bmail = self.ed_bmail.text().strip() or self.ed_user.text().strip()
        bphone = self.ed_bphone.text().strip()
        try:
            imap_port = int(self.ed_imap_port.text().strip() or "993")
        except ValueError:
            imap_port = 993
        return {
            "username": self.ed_user.text().strip(),
            "password": self.ed_pass.text().strip(),
            "display_name": self.ed_name.text().strip() or self.ed_user.text().strip(),
            "villa_owner_id": self.ed_owner.text().strip(),
            "note": self.ed_note.text().strip(),
            "booker_profile": {
                "first_name": bfn,
                "last_name": bln,
                "email": bmail,
                "phone": bphone,
                "same_as_booker": same,
                "guest_first_name": bfn if same else self.ed_gfn.text().strip(),
                "guest_last_name": bln if same else self.ed_gln.text().strip(),
                "guest_email": bmail if same else self.ed_gmail.text().strip(),
                "guest_phone": bphone if same else self.ed_gphone.text().strip(),
            },
            "imap_config": {
                "email": self.ed_imap_email.text().strip(),
                "app_password": self.ed_imap_pass.text().strip(),
                "host": self.ed_imap_host.text().strip(),
                "port": imap_port,
            },
        }


class ManualOtpDialog(QDialog):
    """Hộp thoại nhập mã OTP 6 số thủ công khi IMAP chưa cấu hình hoặc chưa thấy mail."""
    def __init__(self, device_id: str, hotel_name: str, email_hint: str, reason: str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Nhập OTP MyVinpearl — {device_id}")
        self.setMinimumWidth(420)
        v = QVBoxLayout(self)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)

        lbl_title = QLabel(f"📩 Máy [{device_id}] đang chờ mã OTP 6 số")
        lbl_title.setFont(QFont("Segoe UI", 11, QFont.Bold))
        lbl_title.setStyleSheet("color: #F59E0B;")
        v.addWidget(lbl_title)

        info = QLabel(f"Khách sạn: {hotel_name or '—'}\nEmail nhận mã: {email_hint or '—'}")
        info.setStyleSheet("color: #E2E8F0; font-size: 12px;")
        info.setWordWrap(True)
        v.addWidget(info)

        if reason:
            lbl_r = QLabel(f"Ghi chú IMAP: {reason}")
            lbl_r.setStyleSheet("color: #94A3B8; font-size: 11px;")
            lbl_r.setWordWrap(True)
            v.addWidget(lbl_r)

        self.ed_otp = QLineEdit()
        self.ed_otp.setPlaceholderText("Nhập 6 chữ số OTP (VD: 482910)")
        self.ed_otp.setMaxLength(8)
        self.ed_otp.setFont(QFont("Consolas", 16, QFont.Bold))
        self.ed_otp.setAlignment(Qt.AlignCenter)
        v.addWidget(self.ed_otp)

        h = QHBoxLayout()
        h.addStretch()
        btn_cancel = QPushButton("Để tôi tự gõ trên ĐT")
        btn_cancel.setProperty("class", "btn-dark")
        btn_cancel.clicked.connect(self.reject)
        h.addWidget(btn_cancel)

        btn_send = QPushButton("🚀 Bắn OTP xuống ĐT")
        btn_send.setProperty("class", "btn-green")
        btn_send.setDefault(True)
        btn_send.clicked.connect(self._on_submit)
        h.addWidget(btn_send)
        v.addLayout(h)

    def _on_submit(self):
        code = "".join(ch for ch in self.ed_otp.text() if ch.isdigit())
        if len(code) < 4:
            show_modern_alert(self, "Thiếu mã OTP", "Vui lòng nhập đủ 6 chữ số OTP.")
            return
        self._otp_code = code
        self.accept()

    def get_otp_code(self) -> str:
        return getattr(self, "_otp_code", "")


class BookingTaskDialog(QDialog):
    """Hộp thoại tạo / sửa tác vụ (1 máy = 1 App = 1 Tài khoản)."""
    def __init__(
        self,
        accounts: List[Any],
        hotels: List[Any],
        default_profile: Dict[str, Any],
        devices: Optional[List[Any]] = None,
        task_data: Optional[Dict[str, Any]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.is_edit_mode = bool(task_data and task_data.get("id"))
        self.setWindowTitle("Sửa tác vụ đặt phòng" if self.is_edit_mode else "Thêm tác vụ đặt phòng mới (Theo Thiết bị)")
        self.setMinimumSize(820, 660)
        self.resize(880, 720)
        self.accounts = accounts
        self.hotels = hotels
        self.devices = devices or []
        self.default_profile = default_profile
        self.data = task_data or {}
        self.slot_rows: List[Dict[str, Any]] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 16, 20, 16)
        root.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(4, 4, 12, 4)
        v.setSpacing(14)

        # --- Section 1: Chọn Thiết bị & Khung giờ chung ---
        lbl1 = QLabel("1. Chọn Thiết bị & Khung giờ đặt phòng (Áp dụng chung cho tất cả App đã tích)")
        lbl1.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl1.setStyleSheet("color: #38BDF8;")
        v.addWidget(lbl1)

        g1 = QGridLayout()
        g1.setSpacing(10)
        g1.setColumnStretch(1, 2)
        g1.setColumnStretch(3, 1)

        self.cmb_device = NoWheelComboBox()
        self.cmb_device.setSizeAdjustPolicy(NoWheelComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.cmb_device.addItem("(Chạy trực tiếp trên PC / Radar)", "")
        for dev in self.devices:
            self.cmb_device.addItem(f"{dev.device_id} ({dev.device_name})", dev.device_id)

        self.cmb_sched_mode = NoWheelComboBox()
        self.cmb_sched_mode.addItems(["Chạy ngay", "Hẹn giờ"])
        if self.data.get("schedule_mode") == "Hẹn giờ":
            self.cmb_sched_mode.setCurrentIndex(1)

        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm:ss")
        t_str = self.data.get("schedule_time", "12:00:00")
        qt = QTime.fromString(t_str, "HH:mm:ss")
        self.time_edit.setTime(qt if qt.isValid() else QTime(12, 0, 0))

        self.sp_prepare_min = NoWheelSpinBox()
        self.sp_prepare_min.setRange(0, 30)
        self.sp_prepare_min.setSuffix(" phút trước")
        self.sp_prepare_min.setToolTip("VD: Đặt 12:00, chuẩn bị trước 3 phút -> 11:57 tự mở 4 app, điền sẵn KS & ngày chờ lệnh FIRE")
        self.sp_prepare_min.setValue(int(self.data.get("prepare_minutes", 3)))

        g1.addWidget(QLabel("Thiết bị đích:"), 0, 0)
        g1.addWidget(self.cmb_device, 0, 1, 1, 3)

        g1.addWidget(QLabel("Chế độ chạy:"), 1, 0)
        g1.addWidget(self.cmb_sched_mode, 1, 1)
        g1.addWidget(QLabel("Giờ G (VN):"), 1, 2)
        g1.addWidget(self.time_edit, 1, 3)

        g1.addWidget(QLabel("Pha 1 — Mở App điền sẵn:"), 2, 0)
        g1.addWidget(self.sp_prepare_min, 2, 1, 1, 3)
        v.addLayout(g1)

        # Container chứa 5 dòng App nhân bản + chọn Account trên cùng 1 hàng
        self.slots_frame = QFrame()
        self.slots_frame.setStyleSheet(
            "QFrame { background-color: #1A1A1D; border: 1px solid #2E2E2E; border-radius: 8px; }"
        )
        self.slots_layout = QVBoxLayout(self.slots_frame)
        self.slots_layout.setContentsMargins(12, 10, 12, 10)
        self.slots_layout.setSpacing(8)
        v.addWidget(self.slots_frame)

        self.cmb_device.currentIndexChanged.connect(self._rebuild_slot_rows)
        self.cmb_device.blockSignals(True)
        cur_dev = self.data.get("device_id", "")
        if cur_dev:
            d_idx = self.cmb_device.findData(cur_dev)
            if d_idx >= 0:
                self.cmb_device.setCurrentIndex(d_idx)
        elif self.devices:
            self.cmb_device.setCurrentIndex(1)
        self.cmb_device.blockSignals(False)
        self._rebuild_slot_rows()

        # --- Section 2: Thông số phòng & Động cơ săn ---
        lbl2 = QLabel("2. Thông số phòng & Động cơ săn (Mặc định chung cho các App)")
        lbl2.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl2.setStyleSheet("color: #38BDF8;")
        v.addWidget(lbl2)

        g2 = QGridLayout()
        g2.setSpacing(10)
        g2.setColumnStretch(1, 1)
        g2.setColumnStretch(3, 1)

        today = datetime.now()
        default_in = self.data.get("checkin_date") or (today + timedelta(days=7)).strftime("%Y-%m-%d")
        default_out = self.data.get("checkout_date") or (today + timedelta(days=8)).strftime("%Y-%m-%d")

        self.dt_checkin = QDateEdit()
        self.dt_checkin.setCalendarPopup(True)
        self.dt_checkin.setDisplayFormat("yyyy-MM-dd")
        self.dt_checkin.setDate(QDate.fromString(default_in[:10], "yyyy-MM-dd"))

        self.dt_checkout = QDateEdit()
        self.dt_checkout.setCalendarPopup(True)
        self.dt_checkout.setDisplayFormat("yyyy-MM-dd")
        self.dt_checkout.setDate(QDate.fromString(default_out[:10], "yyyy-MM-dd"))

        self.sp_adults = NoWheelSpinBox()
        self.sp_adults.setRange(1, 10)
        self.sp_adults.setToolTip("Số người lớn cho MỖI phòng (VD: 2 phòng × 1 NL = 2 phòng, 2 khách)")
        self.sp_adults.setValue(int(self.data.get("adults", 1)))

        self.sp_children = NoWheelSpinBox()
        self.sp_children.setRange(0, 10)
        self.sp_children.setValue(int(self.data.get("children", 0)))

        self.sp_rooms = NoWheelSpinBox()
        self.sp_rooms.setRange(1, 8)
        self.sp_rooms.setToolTip("Số phòng đặt CÙNG LÚC trong 1 đơn (VD: 2 = Chọn 2 phòng, mỗi phòng X người lớn → Đặt 1 lần)")
        self.sp_rooms.setValue(int(self.data.get("rooms_per_order", self.data.get("rooms", 1))))

        self.sp_target_bookings = NoWheelSpinBox()
        self.sp_target_bookings.setRange(1, 10)
        self.sp_target_bookings.setToolTip("Số đơn đặt NỐI TIẾP (VD: 1 = đặt xong 1 đơn là dừng; 2 = đặt xong đơn 1 tự đặt tiếp đơn 2)")
        self.sp_target_bookings.setValue(int(self.data.get("target_bookings", 1)))

        self.sp_interval = QDoubleSpinBox()
        self.sp_interval.setDecimals(3)
        self.sp_interval.setRange(0.005, 10.0)
        self.sp_interval.setSingleStep(0.01)
        self.sp_interval.setValue(float(self.data.get("scan_interval", 0.01)))

        self.sp_workers = NoWheelSpinBox()
        self.sp_workers.setRange(1, 100)
        self.sp_workers.setValue(int(self.data.get("max_workers", 25)))

        self.tog_ultra = AnimatedToggle(checked=bool(self.data.get("ultra_fast", True)))

        self.cmb_points = NoWheelComboBox()
        self.cmb_points.addItem("Tự động — Điểm thấp nhất (Khuyên dùng)", 0)
        self.cmb_points.addItem("20 điểm", 20)
        self.cmb_points.addItem("40 điểm", 40)
        self.cmb_points.addItem("60 điểm", 60)
        self.cmb_points.addItem("100 điểm", 100)
        self.cmb_points.addItem("150 điểm", 150)
        saved_pts = int(self.data.get("preferred_points", 0))
        pts_idx = self.cmb_points.findData(saved_pts)
        if pts_idx >= 0:
            self.cmb_points.setCurrentIndex(pts_idx)

        self.chk_fallback_points = QCheckBox("Cho phép fallback gói điểm khác (VD: hết 20đ → lấy 40đ)")
        self.chk_fallback_points.setChecked(bool(self.data.get("allow_fallback_points", True)))

        pref_rooms_init = self.data.get("preferred_rooms", [])
        if isinstance(pref_rooms_init, list):
            pref_rooms_str = ", ".join(str(x) for x in pref_rooms_init if x)
        else:
            pref_rooms_str = str(pref_rooms_init or "")
        self.ed_preferred_rooms = QLineEdit(pref_rooms_str)
        self.ed_preferred_rooms.setPlaceholderText("VD: Deluxe Twin, Deluxe King, Grand Deluxe (đặt nối tiếp 1 → 2 → 3)")

        g2.addWidget(QLabel("Ngày Check-in:"), 0, 0)
        g2.addWidget(self.dt_checkin, 0, 1)
        g2.addWidget(QLabel("Ngày Check-out:"), 0, 2)
        g2.addWidget(self.dt_checkout, 0, 3)

        g2.addWidget(QLabel("NL / phòng · Trẻ em:"), 1, 0)
        h_guest_cnt = QHBoxLayout()
        h_guest_cnt.addWidget(self.sp_adults)
        h_guest_cnt.addWidget(self.sp_children)
        g2.addLayout(h_guest_cnt, 1, 1)

        g2.addWidget(QLabel("Phòng/đơn · Số đơn:"), 1, 2)
        h_room_cnt = QHBoxLayout()
        h_room_cnt.addWidget(self.sp_rooms)
        h_room_cnt.addWidget(self.sp_target_bookings)
        g2.addLayout(h_room_cnt, 1, 3)

        g2.addWidget(QLabel("Gói điểm ưu tiên:"), 2, 0)
        g2.addWidget(self.cmb_points, 2, 1)
        g2.addWidget(self.chk_fallback_points, 2, 2, 1, 2)

        g2.addWidget(QLabel("Thứ tự phòng (1→2→3):"), 3, 0)
        g2.addWidget(self.ed_preferred_rooms, 3, 1, 1, 3)

        g2.addWidget(QLabel("Chu kỳ quét (giây):"), 4, 0)
        g2.addWidget(self.sp_interval, 4, 1)
        g2.addWidget(QLabel("Số luồng (Workers):"), 4, 2)
        g2.addWidget(self.sp_workers, 4, 3)

        h_ultra = QHBoxLayout()
        h_ultra.addWidget(self.tog_ultra)
        h_ultra.addWidget(QLabel("Ultra Fast Start (Bắn ngay khi phát hiện allotment)"))
        h_ultra.addStretch()
        g2.addLayout(h_ultra, 5, 0, 1, 4)
        v.addLayout(g2)

        # --- Section 3: Chọn Khách sạn ---
        lbl3 = QLabel("3. Khách sạn mục tiêu")
        lbl3.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl3.setStyleSheet("color: #38BDF8;")
        v.addWidget(lbl3)

        h_hctrl = QHBoxLayout()
        self.ed_hotel_filter = QLineEdit()
        self.ed_hotel_filter.setPlaceholderText("Tìm theo tên hoặc mã khách sạn...")
        self.ed_hotel_filter.textChanged.connect(self._filter_hotels)
        h_hctrl.addWidget(self.ed_hotel_filter, 1)

        btn_all = QPushButton("Chọn tất cả")
        btn_all.setProperty("class", "top-btn")
        btn_all.clicked.connect(lambda: self._toggle_all_hotels(True))
        h_hctrl.addWidget(btn_all)

        btn_none = QPushButton("Bỏ chọn")
        btn_none.setProperty("class", "top-btn")
        btn_none.clicked.connect(lambda: self._toggle_all_hotels(False))
        h_hctrl.addWidget(btn_none)
        v.addLayout(h_hctrl)

        self.list_hotels = QListWidget()
        self.list_hotels.setMinimumHeight(165)
        self.list_hotels.setIconSize(QSize(18, 18))
        self.list_hotels.setStyleSheet(
            "QListWidget { background: #141414; border: 1px solid #2E2E2E; border-radius: 7px; padding: 4px; }"
            "QListWidget::item { padding: 4px 6px; }"
        )
        selected_ids = set(self.data.get("hotel_ids", []))
        for h in self.hotels:
            item = QListWidgetItem(f"[{h.hotel_code or h.display_code}] {h.hotel_name}")
            item.setIcon(get_hotel_icon(h.hotel_name, h.hotel_code or h.display_code, size=18))
            item.setData(Qt.UserRole, h.hotel_id)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if (h.hotel_id in selected_ids or (not selected_ids and h.is_selected)) else Qt.Unchecked)
            self.list_hotels.addItem(item)
        v.addWidget(self.list_hotels)

        self.chk_use_all_if_none = QCheckBox("Tự động quét tất cả khách sạn nếu không tích chọn mục nào")
        self.chk_use_all_if_none.setChecked(bool(self.data.get("use_all_if_none", True)))
        v.addWidget(self.chk_use_all_if_none)

        # --- Section 4: Khách sạn / Khu vực Backup ---
        lbl4 = QLabel("4. Khách sạn / Khu vực Backup (Tự nhảy sang đặt nếu KS chính hết phòng)")
        lbl4.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl4.setStyleSheet("color: #FBBF24;")
        v.addWidget(lbl4)

        self.ed_backup_filter = QLineEdit()
        self.ed_backup_filter.setPlaceholderText("Tìm khách sạn Backup dự phòng...")
        self.ed_backup_filter.textChanged.connect(self._filter_backup_hotels)
        v.addWidget(self.ed_backup_filter)

        self.list_backup_hotels = QListWidget()
        self.list_backup_hotels.setMinimumHeight(110)
        self.list_backup_hotels.setMaximumHeight(140)
        self.list_backup_hotels.setIconSize(QSize(18, 18))
        self.list_backup_hotels.setStyleSheet(
            "QListWidget { background: #141414; border: 1px solid #3B2F14; border-radius: 7px; padding: 4px; }"
            "QListWidget::item { padding: 4px 6px; }"
        )
        backup_ids = set(self.data.get("backup_hotel_ids", []))
        for h in self.hotels:
            b_item = QListWidgetItem(f"[{h.hotel_code or h.display_code}] {h.hotel_name}")
            b_item.setIcon(get_hotel_icon(h.hotel_name, h.hotel_code or h.display_code, size=18))
            b_item.setData(Qt.UserRole, h.hotel_id)
            b_item.setFlags(b_item.flags() | Qt.ItemIsUserCheckable)
            b_item.setCheckState(Qt.Checked if h.hotel_id in backup_ids else Qt.Unchecked)
            self.list_backup_hotels.addItem(b_item)
        v.addWidget(self.list_backup_hotels)

        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        # Footer buttons
        h_btn = QHBoxLayout()
        h_btn.addStretch()
        btn_cancel = QPushButton("Hủy")
        btn_cancel.setProperty("class", "btn-dark")
        btn_cancel.setCursor(QCursor(Qt.PointingHandCursor))
        btn_cancel.clicked.connect(self.reject)
        h_btn.addWidget(btn_cancel)

        btn_save = QPushButton("Lưu tác vụ" if self.is_edit_mode else "Lưu toàn bộ tác vụ đã chọn")
        btn_save.setProperty("class", "btn-green")
        btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        btn_save.clicked.connect(self._on_save)
        h_btn.addWidget(btn_save)
        root.addLayout(h_btn)

    def _clear_slots_layout(self):
        self.slot_rows.clear()

        def _wipe(layout):
            while layout.count():
                item = layout.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.hide()
                    w.setParent(None)
                    w.deleteLater()
                sub = item.layout()
                if sub is not None:
                    _wipe(sub)
                    sub.deleteLater()

        _wipe(self.slots_layout)

    def _account_summary_text(self, username: str) -> str:
        acc = next((a for a in self.accounts if a.username == username), None)
        if not acc:
            return "—"
        bp = (acc.extra or {}).get("booker_profile") or {}
        fn = bp.get("first_name") or self.default_profile.get("first_name", "")
        ln = bp.get("last_name") or self.default_profile.get("last_name", "")
        phone = bp.get("phone") or self.default_profile.get("phone", "")
        name = f"{ln} {fn}".strip() or acc.display_name
        return f"{name}" + (f" · {phone}" if phone else "")

    def _rebuild_slot_rows(self):
        self._clear_slots_layout()
        dev_id = self.cmb_device.currentData() or ""
        dev = next((d for d in self.devices if d.device_id == dev_id), None)

        hdr_text = (
            f"Gán tài khoản cho thiết bị {dev.device_id} (1 máy = 1 tài khoản — PC tự đẩy thông tin đăng nhập & đặt phòng):"
            if dev else "Chọn tài khoản chạy trực tiếp trên PC / Radar:"
        )
        hdr = QLabel(hdr_text)
        hdr.setStyleSheet("background: transparent; color: #94A3B8; font-size: 12px; font-weight: 600; border: none;")
        self.slots_layout.addWidget(hdr)

        preset_acc = self.data.get("account_username", "")
        if not preset_acc and dev and dev.app_slots:
            preset_acc = dev.app_slots[0].assigned_account
        rows_spec = [(1, "Luồng máy" if dev else "PC Radar", preset_acc, True)]

        for idx_i, (slot_idx, slot_lbl, preset_acc, default_checked) in enumerate(rows_spec):
            h_row = QHBoxLayout()
            h_row.setSpacing(10)

            chk = QCheckBox(slot_lbl)
            chk.setChecked(default_checked)
            chk.setFixedWidth(90)
            chk.setStyleSheet("background: transparent; font-weight: 600; color: #93C5FD; border: none;")

            cmb = NoWheelComboBox()
            cmb.setSizeAdjustPolicy(NoWheelComboBox.AdjustToMinimumContentsLengthWithIcon)
            for acc in self.accounts:
                lbl_a = f"{acc.username}" + (f" ({acc.display_name})" if acc.display_name and acc.display_name != acc.username else "")
                cmb.addItem(lbl_a, acc.username)
            if not self.accounts:
                cmb.addItem("(Chưa có tài khoản)", "")
            else:
                match_i = cmb.findData(preset_acc) if preset_acc else -1
                if match_i >= 0:
                    cmb.setCurrentIndex(match_i)
                else:
                    cmb.setCurrentIndex(idx_i % len(self.accounts))

            lbl_info = QLabel(self._account_summary_text(cmb.currentData() or ""))
            lbl_info.setFixedWidth(210)
            lbl_info.setStyleSheet("background: transparent; color: #94A3B8; font-size: 11.5px; border: none;")
            cmb.currentIndexChanged.connect(lambda _i, c=cmb, l=lbl_info: l.setText(self._account_summary_text(c.currentData() or "")))

            h_row.addWidget(chk)
            h_row.addWidget(cmb, 1)
            h_row.addWidget(lbl_info)
            self.slots_layout.addLayout(h_row)
            self.slot_rows.append({"slot_index": slot_idx, "chk": chk, "cmb": cmb})

    def _filter_hotels(self, text: str):
        q = text.strip().lower()
        for i in range(self.list_hotels.count()):
            item = self.list_hotels.item(i)
            item.setHidden(bool(q) and q not in item.text().lower())

    def _filter_backup_hotels(self, text: str):
        q = text.strip().lower()
        for i in range(self.list_backup_hotels.count()):
            item = self.list_backup_hotels.item(i)
            item.setHidden(bool(q) and q not in item.text().lower())

    def _selected_backup_hotel_ids(self) -> List[str]:
        ids = []
        for i in range(self.list_backup_hotels.count()):
            item = self.list_backup_hotels.item(i)
            if item.checkState() == Qt.Checked:
                ids.append(item.data(Qt.UserRole))
        return ids

    def _toggle_all_hotels(self, checked: bool):
        state = Qt.Checked if checked else Qt.Unchecked
        for i in range(self.list_hotels.count()):
            item = self.list_hotels.item(i)
            if not item.isHidden():
                item.setCheckState(state)

    def _selected_hotel_ids(self) -> List[str]:
        ids = []
        for i in range(self.list_hotels.count()):
            item = self.list_hotels.item(i)
            if item.checkState() == Qt.Checked:
                ids.append(item.data(Qt.UserRole))
        return ids

    def _on_save(self):
        if not any(r["chk"].isChecked() for r in self.slot_rows):
            show_modern_alert(self, "Chưa chọn App", "Vui lòng tích chọn ít nhất 1 App để tạo tác vụ.")
            return
        if not self._selected_hotel_ids() and not self.chk_use_all_if_none.isChecked():
            show_modern_alert(self, "Thiếu khách sạn", "Vui lòng chọn ít nhất 1 khách sạn mục tiêu (hoặc bật tùy chọn quét tất cả).")
            return
        if self.dt_checkout.date() <= self.dt_checkin.date():
            show_modern_alert(self, "Ngày không hợp lệ", "Ngày Check-out phải lớn hơn ngày Check-in.")
            return
        self.accept()

    def get_tasks_list(self) -> List[Dict[str, Any]]:
        """Trả về danh sách tác vụ cho tất cả các App đã tích (4 App -> 4 tác vụ dùng chung giờ/phòng/backup)."""
        h_ids = self._selected_hotel_ids()
        b_ids = self._selected_backup_hotel_ids()
        use_all = bool(self.chk_use_all_if_none.isChecked())
        h_map = {h.hotel_id: h.hotel_name for h in self.hotels}
        h_names = [h_map.get(hid, hid) for hid in h_ids] if h_ids else (["Tất cả khách sạn"] if use_all else [])
        b_names = [h_map.get(hid, hid) for hid in b_ids if hid not in set(h_ids)]
        dev_id = self.cmb_device.currentData() or ""
        pref_rooms = [x.strip() for x in self.ed_preferred_rooms.text().split(",") if x.strip()]

        common = {
            "device_id": dev_id,
            "schedule_mode": self.cmb_sched_mode.currentText(),
            "schedule_time": self.time_edit.time().toString("HH:mm:ss"),
            "prepare_minutes": int(self.sp_prepare_min.value()),
            "checkin_date": self.dt_checkin.date().toString("yyyy-MM-dd"),
            "checkout_date": self.dt_checkout.date().toString("yyyy-MM-dd"),
            "adults": self.sp_adults.value(),
            "children": self.sp_children.value(),
            "rooms": self.sp_rooms.value(),
            "rooms_per_order": self.sp_rooms.value(),
            "target_bookings": self.sp_target_bookings.value(),
            "preferred_points": int(self.cmb_points.currentData()) if self.cmb_points.currentData() is not None else 0,
            "allow_fallback_points": bool(self.chk_fallback_points.isChecked()),
            "preferred_rooms": pref_rooms,
            "scan_interval": float(self.sp_interval.value()),
            "max_workers": int(self.sp_workers.value()),
            "ultra_fast": bool(self.tog_ultra.isChecked()),
            "use_all_if_none": use_all,
            "hotel_ids": h_ids,
            "hotel_names": h_names,
            "backup_hotel_ids": b_ids,
            "backup_hotel_names": b_names,
        }
        out = []
        for r in self.slot_rows:
            if r["chk"].isChecked():
                item = dict(common)
                item["slot_index"] = int(r["slot_index"])
                item["account_username"] = r["cmb"].currentData() or ""
                out.append(item)
        return out

    def get_data(self) -> Dict[str, Any]:
        tasks = self.get_tasks_list()
        return tasks[0] if tasks else {}
