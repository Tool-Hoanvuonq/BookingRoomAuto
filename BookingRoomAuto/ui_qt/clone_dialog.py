"""Dialog Nhân bản App 1-Click qua USB ngay trong PC Tool (không cần Shizuku, không cần file .bat)."""
import threading
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QCursor, QFont
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)


PRESET_APPS = [
    ("MyVinpearl (Mặc định)", "net.cloudhms.booking.vinpearl"),
    ("Google Chrome", "com.android.chrome"),
    ("Facebook", "com.facebook.katana"),
    ("Zalo", "com.zing.zalo"),
    ("Tự nhập Package Name...", ""),
]


class CloneAppUsbDialog(QDialog):
    sig_log = pyqtSignal(str)
    sig_done = pyqtSignal(bool, str)

    def __init__(self, device_manager, parent=None):
        super().__init__(parent)
        self.device_manager = device_manager
        self._running = False
        self.setWindowTitle("YUNO TECH — Nhân bản App 1-Click qua USB (Không cần Shizuku)")
        self.setMinimumSize(620, 480)
        self.setStyleSheet(
            """
            QDialog { background: #0C0E14; color: #F4F4F5; }
            QLabel { color: #E4E4E7; }
            QComboBox, QLineEdit {
                background: #141722; color: #FAFAFA; border: 1px solid #272B3A;
                border-radius: 7px; padding: 7px 10px; font-size: 12.5px;
            }
            QPlainTextEdit {
                background: #08090D; color: #A1A1AA; border: 1px solid #222634;
                border-radius: 8px; padding: 8px; font-family: Consolas; font-size: 11.5px;
            }
            QPushButton {
                border-radius: 8px; padding: 8px 14px; font-weight: 600; font-size: 12.5px;
            }
            """
        )

        self.sig_log.connect(self._append_log)
        self.sig_done.connect(self._on_finished)

        v = QVBoxLayout(self)
        v.setContentsMargins(18, 16, 18, 16)
        v.setSpacing(10)

        hdr = QLabel("📱 NHÂN BẢN APP SẠCH QUA USB (1-CLICK · QUA PLAY INTEGRITY 100%)")
        hdr.setFont(QFont("Segoe UI", 12, QFont.Bold))
        hdr.setStyleSheet("color: #F97316;")
        v.addWidget(hdr)

        sub = QLabel(
            "Cắm cáp USB điện thoại (bật Gỡ lỗi USB) → chọn máy → bấm Nhân bản. "
            "Xong rút cáp & tắt Tùy chọn nhà phát triển để dùng mãi không cần Shizuku."
        )
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #94A3B8; font-size: 11.5px;")
        v.addWidget(sub)

        # Row 1: Chọn thiết bị USB
        r1 = QHBoxLayout()
        r1.addWidget(QLabel("Thiết bị USB:"))
        self.cb_device = QComboBox()
        r1.addWidget(self.cb_device, 1)
        self.btn_refresh = QPushButton("🔄 Quét USB")
        self.btn_refresh.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_refresh.setStyleSheet("background: #1E293B; color: #E2E8F0; border: 1px solid #334155;")
        self.btn_refresh.clicked.connect(self.refresh_usb_devices)
        r1.addWidget(self.btn_refresh)
        v.addLayout(r1)

        # Row 2: Chọn App cần nhân bản
        r2 = QHBoxLayout()
        r2.addWidget(QLabel("App nhân bản:"))
        self.cb_app = QComboBox()
        for label, pkg in PRESET_APPS:
            self.cb_app.addItem(label, pkg)
        self.cb_app.currentIndexChanged.connect(self._on_app_changed)
        r2.addWidget(self.cb_app, 1)

        self.ed_pkg = QLineEdit("net.cloudhms.booking.vinpearl")
        self.ed_pkg.setPlaceholderText("VD: net.cloudhms.booking.vinpearl")
        r2.addWidget(self.ed_pkg, 1)
        v.addLayout(r2)

        # Row 3: Số bản + tùy chọn cài APK companion
        r3 = QHBoxLayout()
        r3.addWidget(QLabel("Số bản tổng:"))
        self.cb_slots = QComboBox()
        self.cb_slots.addItem("2 bản (Chia đôi 50/50 — khuyên dùng 6GB RAM)", 2)
        self.cb_slots.addItem("3 bản (8GB RAM trở lên)", 3)
        self.cb_slots.addItem("4 bản (Samsung 12GB RAM / Freeform)", 4)
        self.cb_slots.setCurrentIndex(0)
        r3.addWidget(self.cb_slots, 1)

        self.chk_install_apk = QCheckBox("Cài Agent APK vào từng Profile (bắt buộc)")
        self.chk_install_apk.setChecked(True)
        self.chk_install_apk.setStyleSheet("color: #34D399; font-weight: 600;")
        r3.addWidget(self.chk_install_apk)
        v.addLayout(r3)

        # Live log
        self.txt_log = QPlainTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setPlainText("[Sẵn sàng] Cắm cáp USB điện thoại rồi bấm 'Quét USB'.")
        v.addWidget(self.txt_log, 1)

        # Footer buttons (100% USB chuẩn, bỏ hẳn Shizuku)
        foot = QHBoxLayout()
        self.btn_diag = QPushButton("🩺 Kiểm tra Máy (4 tiêu chí)")
        self.btn_diag.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_diag.setToolTip("Đo RAM, resizeableActivity, số Profile và trạng thái Trợ năng theo từng User")
        self.btn_diag.setStyleSheet("background: #1E293B; color: #38BDF8; border: 1px solid #334155;")
        self.btn_diag.clicked.connect(self._run_diagnostic)
        foot.addWidget(self.btn_diag)

        foot.addStretch()
        self.btn_close = QPushButton("Đóng")
        self.btn_close.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_close.setStyleSheet("background: #1F2430; color: #D4D4D8; border: 1px solid #2E3446;")
        self.btn_close.clicked.connect(self.close)
        foot.addWidget(self.btn_close)

        self.btn_run = QPushButton("▶  Provision && Nhân bản (USB)")
        self.btn_run.setCursor(QCursor(Qt.PointingHandCursor))
        self.btn_run.setStyleSheet("background: #F97316; color: #09090B; font-weight: 700;")
        self.btn_run.clicked.connect(self._start_clone)
        foot.addWidget(self.btn_run)
        v.addLayout(foot)

        self.refresh_usb_devices()

    def _on_app_changed(self):
        pkg = self.cb_app.currentData()
        if pkg:
            self.ed_pkg.setText(pkg)
            self.ed_pkg.setReadOnly(True)
        else:
            self.ed_pkg.setReadOnly(False)
            self.ed_pkg.setFocus()

    def _append_log(self, msg: str):
        self.txt_log.appendPlainText(msg)

    def refresh_usb_devices(self):
        self.cb_device.clear()
        devs = self.device_manager.list_usb_adb_devices()
        if not devs:
            self.cb_device.addItem("❌ Chưa thấy điện thoại USB nào (kiểm tra cáp + Gỡ lỗi USB)", "")
            return
        for d in devs:
            st = "Sẵn sàng" if d["state"] == "device" else "Chưa bấm Cho phép trên ĐT"
            self.cb_device.addItem(f"{d['serial']} · {d['model']} ({st})", d["serial"])

    def _start_clone(self):
        if self._running:
            return
        serial = self.cb_device.currentData()
        if not serial:
            self._append_log("⚠ Chưa có điện thoại USB hợp lệ. Cắm cáp + bật Gỡ lỗi USB rồi bấm 'Quét USB'.")
            return
        pkg = self.ed_pkg.text().strip()
        if not pkg:
            self._append_log("⚠ Vui lòng nhập Package Name ứng dụng cần nhân bản.")
            return
        slots = int(self.cb_slots.currentData() or 4)
        inst_apk = self.chk_install_apk.isChecked()

        self._running = True
        self.btn_run.setEnabled(False)
        self.btn_run.setText("⏳ Đang nhân bản...")
        self.txt_log.clear()

        def _worker():
            ok, summary = self.device_manager.clone_app_via_usb(
                serial=serial,
                package_name=pkg,
                target_slots=slots,
                install_companion_apk=inst_apk,
                on_log=lambda m: self.sig_log.emit(m),
            )
            self.sig_done.emit(ok, summary)

        threading.Thread(target=_worker, daemon=True).start()

    def _run_diagnostic(self):
        if self._running:
            return
        serial = self.cb_device.currentData()
        if not serial:
            self._append_log("⚠ Chưa có điện thoại USB hợp lệ. Cắm cáp + bật Gỡ lỗi USB rồi bấm 'Quét USB'.")
            return
        pkg = self.ed_pkg.text().strip() or "net.cloudhms.booking.vinpearl"
        self._running = True
        self.btn_diag.setEnabled(False)
        self.btn_run.setEnabled(False)
        self.txt_log.clear()

        def _worker():
            ok, summary = self.device_manager.verify_device_readiness(
                serial=serial,
                package_name=pkg,
                on_log=lambda m: self.sig_log.emit(m),
            )
            self.sig_done.emit(ok, summary)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_finished(self, ok: bool, summary: str):
        self._running = False
        self.btn_run.setEnabled(True)
        self.btn_diag.setEnabled(True)
        self.btn_run.setText("▶  Provision & Nhân bản (USB)")
        self._append_log(f"\n{'✔' if ok else '✖'} {summary}")

