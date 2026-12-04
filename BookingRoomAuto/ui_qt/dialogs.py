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
        self.resize(640, 560)
        data = account_data or {}
        bp = dict((data.get("extra") or {}).get("booker_profile") or {})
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
        }


class BookingTaskDialog(QDialog):
    """Hộp thoại tạo / sửa tác vụ săn phòng: chỉ chọn Tài khoản + Phòng + Khung giờ + Khách sạn."""
    def __init__(
        self,
        accounts: List[Any],
        hotels: List[Any],
        default_profile: Dict[str, Any],
        task_data: Optional[Dict[str, Any]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Sửa tác vụ đặt phòng" if task_data else "Thêm tác vụ đặt phòng mới")
        self.resize(740, 610)
        self.accounts = accounts
        self.hotels = hotels
        self.default_profile = default_profile
        data = task_data or {}

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        v = QVBoxLayout(body)
        v.setContentsMargins(2, 2, 8, 2)
        v.setSpacing(14)

        # --- Section 1: Chọn Tài khoản & Khung giờ ---
        lbl1 = QLabel("1. Tài khoản & Khung giờ săn phòng")
        lbl1.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl1.setStyleSheet("color: #38BDF8;")
        v.addWidget(lbl1)

        g1 = QGridLayout()
        g1.setSpacing(10)

        self.cmb_account = NoWheelComboBox()
        for acc in accounts:
            label = f"{acc.username}" + (f" ({acc.display_name})" if acc.display_name and acc.display_name != acc.username else "")
            self.cmb_account.addItem(label, acc.username)
        if not accounts:
            self.cmb_account.addItem("(Chưa có tài khoản — vào tab Tài khoản để thêm)", "")

        cur_acc = data.get("account_username", "")
        if cur_acc:
            idx = self.cmb_account.findData(cur_acc)
            if idx >= 0:
                self.cmb_account.setCurrentIndex(idx)

        self.cmb_sched_mode = NoWheelComboBox()
        self.cmb_sched_mode.addItems(["Chạy ngay", "Hẹn giờ"])
        if data.get("schedule_mode") == "Hẹn giờ":
            self.cmb_sched_mode.setCurrentIndex(1)

        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm:ss")
        t_str = data.get("schedule_time", "08:00:00")
        qt = QTime.fromString(t_str, "HH:mm:ss")
        self.time_edit.setTime(qt if qt.isValid() else QTime(8, 0, 0))

        g1.addWidget(QLabel("Tài khoản Vinpearl:"), 0, 0)
        g1.addWidget(self.cmb_account, 0, 1, 1, 3)

        g1.addWidget(QLabel("Chế độ chạy:"), 1, 0)
        g1.addWidget(self.cmb_sched_mode, 1, 1)
        g1.addWidget(QLabel("Giờ đặt phòng (VN):"), 1, 2)
        g1.addWidget(self.time_edit, 1, 3)
        v.addLayout(g1)

        # Card tóm tắt thông tin tự động lấy từ Tài khoản đã chọn
        self.lbl_acc_preview = QLabel()
        self.lbl_acc_preview.setWordWrap(True)
        self.lbl_acc_preview.setStyleSheet(
            "background-color: #1F1F1F; border: 1px solid #2E2E2E; border-radius: 7px; "
            "padding: 8px 12px; color: #CBD5E1; font-size: 12px;"
        )
        v.addWidget(self.lbl_acc_preview)
        self.cmb_account.currentIndexChanged.connect(self._update_account_preview)
        self._update_account_preview()

        # --- Section 2: Thông số phòng & Động cơ săn ---
        lbl2 = QLabel("2. Thông số phòng & Động cơ săn")
        lbl2.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lbl2.setStyleSheet("color: #38BDF8;")
        v.addWidget(lbl2)

        g2 = QGridLayout()
        g2.setSpacing(10)

        today = datetime.now()
        default_in = data.get("checkin_date") or (today + timedelta(days=7)).strftime("%Y-%m-%d")
        default_out = data.get("checkout_date") or (today + timedelta(days=8)).strftime("%Y-%m-%d")

        self.dt_checkin = QDateEdit()
        self.dt_checkin.setCalendarPopup(True)
        self.dt_checkin.setDisplayFormat("yyyy-MM-dd")
        self.dt_checkin.setDate(QDate.fromString(default_in[:10], "yyyy-MM-dd"))

        self.dt_checkout = QDateEdit()
        self.dt_checkout.setCalendarPopup(True)
        self.dt_checkout.setDisplayFormat("yyyy-MM-dd")
        self.dt_checkout.setDate(QDate.fromString(default_out[:10], "yyyy-MM-dd"))

        self.sp_adults = NoWheelSpinBox()
        self.sp_adults.setRange(1, 20)
        self.sp_adults.setValue(int(data.get("adults", 2)))

        self.sp_children = NoWheelSpinBox()
        self.sp_children.setRange(0, 10)
        self.sp_children.setValue(int(data.get("children", 0)))

        self.sp_rooms = NoWheelSpinBox()
        self.sp_rooms.setRange(1, 10)
        self.sp_rooms.setValue(int(data.get("rooms", 1)))

        self.sp_interval = QDoubleSpinBox()
        self.sp_interval.setDecimals(3)
        self.sp_interval.setRange(0.005, 10.0)
        self.sp_interval.setSingleStep(0.01)
        self.sp_interval.setValue(float(data.get("scan_interval", 0.01)))

        self.sp_workers = NoWheelSpinBox()
        self.sp_workers.setRange(1, 100)
        self.sp_workers.setValue(int(data.get("max_workers", 25)))

        self.tog_ultra = AnimatedToggle(checked=bool(data.get("ultra_fast", True)))

        g2.addWidget(QLabel("Ngày Check-in:"), 0, 0)
        g2.addWidget(self.dt_checkin, 0, 1)
        g2.addWidget(QLabel("Ngày Check-out:"), 0, 2)
        g2.addWidget(self.dt_checkout, 0, 3)

        g2.addWidget(QLabel("Người lớn / Trẻ em:"), 1, 0)
        h_guest_cnt = QHBoxLayout()
        h_guest_cnt.addWidget(self.sp_adults)
        h_guest_cnt.addWidget(self.sp_children)
        g2.addLayout(h_guest_cnt, 1, 1)

        g2.addWidget(QLabel("Số phòng:"), 1, 2)
        g2.addWidget(self.sp_rooms, 1, 3)

        g2.addWidget(QLabel("Chu kỳ quét (giây):"), 2, 0)
        g2.addWidget(self.sp_interval, 2, 1)
        g2.addWidget(QLabel("Số luồng (Workers):"), 2, 2)
        g2.addWidget(self.sp_workers, 2, 3)

        h_ultra = QHBoxLayout()
        h_ultra.addWidget(self.tog_ultra)
        h_ultra.addWidget(QLabel("Ultra Fast Start (Bắn ngay khi phát hiện allotment)"))
        h_ultra.addStretch()
        g2.addLayout(h_ultra, 3, 0, 1, 4)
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
        self.list_hotels.setMinimumHeight(175)
        self.list_hotels.setIconSize(QSize(18, 18))
        self.list_hotels.setStyleSheet(
            "QListWidget { background: #141414; border: 1px solid #2E2E2E; border-radius: 7px; padding: 4px; }"
            "QListWidget::item { padding: 4px 6px; }"
        )
        selected_ids = set(data.get("hotel_ids", []))
        for h in self.hotels:
            item = QListWidgetItem(f"[{h.hotel_code or h.display_code}] {h.hotel_name}")
            item.setIcon(get_hotel_icon(h.hotel_name, h.hotel_code or h.display_code, size=18))
            item.setData(Qt.UserRole, h.hotel_id)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if (h.hotel_id in selected_ids or (not selected_ids and h.is_selected)) else Qt.Unchecked)
            self.list_hotels.addItem(item)
        v.addWidget(self.list_hotels)

        self.chk_use_all_if_none = QCheckBox("Tự động quét tất cả khách sạn nếu không tích chọn mục nào")
        self.chk_use_all_if_none.setChecked(bool(data.get("use_all_if_none", True)))
        v.addWidget(self.chk_use_all_if_none)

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

        btn_save = QPushButton("Lưu tác vụ")
        btn_save.setProperty("class", "btn-green")
        btn_save.setCursor(QCursor(Qt.PointingHandCursor))
        btn_save.clicked.connect(self._on_save)
        h_btn.addWidget(btn_save)
        root.addLayout(h_btn)

    def _update_account_preview(self):
        uname = self.cmb_account.currentData() or ""
        acc = next((a for a in self.accounts if a.username == uname), None)
        if not acc:
            self.lbl_acc_preview.setText("ℹ️ Chưa chọn tài khoản — cấu hình người đặt & Villa Owner trong tab Tài khoản.")
            return
        bp = (acc.extra or {}).get("booker_profile") or {}
        fn = bp.get("first_name") or self.default_profile.get("first_name", "")
        ln = bp.get("last_name") or self.default_profile.get("last_name", "")
        phone = bp.get("phone") or self.default_profile.get("phone", "—")
        owner = acc.villa_owner_id or "Auto 2026"
        full_name = f"{ln} {fn}".strip() or "(Mặc định)"
        self.lbl_acc_preview.setText(
            f"👤 <b>Người đặt:</b> {full_name}  |  <b>SĐT:</b> {phone}  |  <b>Villa Owner:</b> {owner}"
        )

    def _filter_hotels(self, text: str):
        q = text.strip().lower()
        for i in range(self.list_hotels.count()):
            item = self.list_hotels.item(i)
            item.setHidden(bool(q) and q not in item.text().lower())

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
        if not self._selected_hotel_ids() and not self.chk_use_all_if_none.isChecked():
            show_modern_alert(self, "Thiếu khách sạn", "Vui lòng chọn ít nhất 1 khách sạn mục tiêu (hoặc bật tùy chọn quét tất cả).")
            return
        if self.dt_checkout.date() <= self.dt_checkin.date():
            show_modern_alert(self, "Ngày không hợp lệ", "Ngày Check-out phải lớn hơn ngày Check-in.")
            return
        self.accept()

    def get_data(self) -> Dict[str, Any]:
        h_ids = self._selected_hotel_ids()
        use_all = bool(self.chk_use_all_if_none.isChecked())
        h_map = {h.hotel_id: h.hotel_name for h in self.hotels}
        h_names = [h_map.get(hid, hid) for hid in h_ids] if h_ids else (["Tất cả khách sạn"] if use_all else [])
        return {
            "account_username": self.cmb_account.currentData() or "",
            "schedule_mode": self.cmb_sched_mode.currentText(),
            "schedule_time": self.time_edit.time().toString("HH:mm:ss"),
            "checkin_date": self.dt_checkin.date().toString("yyyy-MM-dd"),
            "checkout_date": self.dt_checkout.date().toString("yyyy-MM-dd"),
            "adults": self.sp_adults.value(),
            "children": self.sp_children.value(),
            "rooms": self.sp_rooms.value(),
            "scan_interval": float(self.sp_interval.value()),
            "max_workers": int(self.sp_workers.value()),
            "ultra_fast": bool(self.tog_ultra.isChecked()),
            "use_all_if_none": use_all,
            "hotel_ids": h_ids,
            "hotel_names": h_names,
        }
