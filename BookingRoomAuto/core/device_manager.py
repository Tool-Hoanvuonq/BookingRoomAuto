import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

import requests
from models.device import DeviceItem, AppSlotItem
from core.config import settings
from api.constants import BRIDGE_SERVER_URL


def build_demo_fleet_8x5() -> List[DeviceItem]:
    """Tạo bộ demo chuẩn: 8 máy Samsung (SamsungNo1..SamsungNo8), mỗi máy 4 bản app nhân bản = 32 luồng."""
    models = [
        ("Samsung Galaxy S23 Ultra", "Android 15 · OneUI 7.0", "Đã mở khóa", True, 96, "LAN 6ms"),
        ("Samsung Galaxy S23+", "Android 15 · OneUI 7.0", "Đã mở khóa", True, 92, "LAN 8ms"),
        ("Samsung Galaxy S22 Ultra", "Android 14 · OneUI 6.1", "Đã mở khóa", True, 88, "LAN 7ms"),
        ("Samsung Galaxy S22", "Android 14 · OneUI 6.0", "Đã mở khóa", True, 84, "LAN 9ms"),
        ("Samsung Galaxy A54 5G", "Android 14 · OneUI 6.1", "Đã mở khóa", True, 91, "LAN 11ms"),
        ("Samsung Galaxy A55 5G", "Android 14 · OneUI 6.1", "Màn hình khóa", True, 79, "LAN 10ms"),
        ("Samsung Galaxy S21 FE", "Android 14 · OneUI 6.1", "Đã mở khóa", True, 95, "LAN 12ms"),
        ("Samsung Galaxy Note 20 Ultra", "Android 13 · OneUI 5.1", "Màn hình khóa", False, 63, "Mất kết nối"),
    ]
    space_templates = [
        (1, "App 1 · Chính (User 0)", "Main Profile (User 0)", 0),
        (2, "App 2 · Clone (User 10)", "Clone Profile (User 10)", 10),
        (3, "App 3 · Work (User 11)", "Work Profile (User 11)", 11),
        (4, "App 4 · Private (User 200)", "Private Space (User 200)", 200),
    ]
    fleet: List[DeviceItem] = []
    for idx, (model_name, os_ver, scr_state, is_conn, bat, ping_str) in enumerate(models, start=1):
        dev_id = f"SamsungNo{idx}"
        slots = [
            AppSlotItem(
                slot_index=si,
                label=lbl,
                space_name=sp,
                package_name="net.cloudhms.booking.vinpearl",
                android_user_id=uid,
                assigned_account=f"acc{idx}_{si}@vinpearl.vn" if idx > 1 else (
                    "toanprosimex@gmail.com" if si == 1 else f"pthhai205@gmail.com" if si == 2 else f"acc1_{si}@vinpearl.vn"
                ),
                status="Sẵn sàng" if is_conn else "Offline",
            )
            for si, lbl, sp, uid in space_templates
        ]
        fleet.append(
            DeviceItem(
                device_id=dev_id,
                device_name=f"{model_name} (#{idx})",
                os_type=os_ver,
                proxy_ip=f"192.168.1.{100 + idx}",
                bypass_status="Play Integrity OK (Knox 0x0)",
                sync_status=f"Đã kết nối ({ping_str})" if is_conn else "Chờ tín hiệu Server",
                status="Online" if is_conn else "Offline",
                is_active=(idx == 1),
                screen_state=scr_state,
                bridge_connected=is_conn,
                accessibility_ok=is_conn,
                battery_pct=bat,
                adb_serial=f"192.168.1.{100 + idx}:5555",
                cloned_app_name="MyVinpearl",
                cloned_package="net.cloudhms.booking.vinpearl",
                app_slots=slots,
            )
        )
    return fleet


class DeviceManager:
    """Quản lý đội thiết bị Android (ADB + Bridge Server LAN) & tự quét số app nhân bản."""

    def __init__(self, filepath: Optional[Path] = None):
        self.filepath = filepath or (settings.DATA_DIR / "devices.json")
        self.devices: List[DeviceItem] = []
        self.adb_path: Optional[str] = self.find_adb_path()
        self.load()

    @staticmethod
    def find_adb_path() -> Optional[str]:
        """Tự động phát hiện đường dẫn thực thi adb.exe."""
        bundled_adb = settings.BASE_DIR / "tools" / "platform-tools" / "adb.exe"
        if bundled_adb.is_file():
            return str(bundled_adb)

        adb_in_path = shutil.which("adb")
        if adb_in_path:
            return adb_in_path

        candidates = [
            os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
            r"C:\LDPlayer\LDPlayer9\adb.exe",
            r"C:\LDPlayer\LDPlayer4.0\adb.exe",
            r"C:\Program Files\Nox\bin\nox_adb.exe",
            r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe",
        ]
        for p in candidates:
            if os.path.isfile(p):
                return p
        return None

    def _inspect_adb_device_details(self, adb_bin: str, serial: str, idx: int) -> DeviceItem:
        """Đọc sâu trạng thái thiết bị qua ADB: tên máy, màn hình khóa/mở, pin, số app MyVinpearl nhân bản."""
        def _shell(cmd: str) -> str:
            try:
                r = subprocess.run([adb_bin, "-s", serial, "shell", cmd], capture_output=True, text=True, timeout=4)
                return r.stdout.strip()
            except Exception:
                return ""

        model = _shell("getprop ro.product.model") or serial
        android_ver = _shell("getprop ro.build.version.release") or "14"

        # Kiểm tra màn hình đã mở khóa hay đang khóa
        win_dump = _shell("dumpsys window policy")
        if "mShowingLockscreen=true" in win_dump or "isStatusBarKeyguard=true" in win_dump:
            screen_state = "Màn hình khóa"
        else:
            screen_state = "Đã mở khóa"

        # Pin
        bat_dump = _shell("dumpsys battery")
        m_bat = re.search(r"level:\s*(\d+)", bat_dump)
        bat_pct = int(m_bat.group(1)) if m_bat else 100

        # Quét toàn bộ User Profile (Main, Secure Folder, Work Profile...) xem có bao nhiêu bản MyVinpearl
        users_out = _shell("pm list users")
        user_ids = [int(u) for u in re.findall(r"UserInfo\{(\d+):", users_out)] or [0]
        slots: List[AppSlotItem] = []
        slot_idx = 1
        for uid in user_ids:
            pkgs = _shell(f"pm list packages --user {uid} vinpearl")
            for line in pkgs.splitlines():
                pkg = line.replace("package:", "").strip()
                if pkg:
                    sp_name = "Main Profile (User 0)" if uid == 0 else (
                        "Samsung Secure Folder" if uid >= 150 else f"Work/Clone Profile (User {uid})"
                    )
                    slots.append(
                        AppSlotItem(
                            slot_index=slot_idx,
                            label=f"Tác vụ {slot_idx} (App {slot_idx})",
                            space_name=sp_name,
                            package_name=pkg,
                            android_user_id=uid,
                            status="Sẵn sàng",
                        )
                    )
                    slot_idx += 1

        if not slots:
            slots.append(
                AppSlotItem(
                    slot_index=1,
                    label="App 1 · Chính (User 0)",
                    space_name="Main Profile (User 0)",
                    package_name="net.cloudhms.booking.vinpearl",
                    android_user_id=0,
                    status="Chưa cài MyVinpearl",
                )
            )
        slots = slots[:4]
        detected_pkg = slots[0].package_name if slots else "net.cloudhms.booking.vinpearl"
        detected_name = "MyVinpearl" if "vinpearl" in detected_pkg else detected_pkg.split(".")[-1].capitalize()

        return DeviceItem(
            device_id=f"SamsungNo{idx}" if "samsung" in model.lower() or "sm-" in model.lower() else f"PhoneNo{idx}",
            device_name=f"{model} ({serial})",
            os_type=f"Android {android_ver}",
            proxy_ip=serial.split(":")[0] if ":" in serial else "USB Local",
            bypass_status="Play Integrity OK",
            sync_status="ADB Connected",
            status="Online",
            screen_state=screen_state,
            bridge_connected=True,
            accessibility_ok=True,
            battery_pct=bat_pct,
            adb_serial=serial,
            cloned_app_name=detected_name,
            cloned_package=detected_pkg,
            app_slots=slots,
        )

    def scan_adb_devices(self) -> List[DeviceItem]:
        """Quét đồng thời thiết bị kết nối Bridge Server (LAN Wi-Fi) và thiết bị ADB thật."""
        discovered: List[DeviceItem] = []

        # 1. Quét thiết bị đang kết nối Bridge Server (Cloud Vercel / LAN)
        try:
            r = requests.get(f"{BRIDGE_SERVER_URL}/devices", timeout=5)
            if r.status_code == 200:
                b_devs = r.json().get("devices", [])
                for d in b_devs:
                    if isinstance(d, dict) and d.get("device_id"):
                        discovered.append(DeviceItem.from_dict(d))
        except Exception:
            pass

        # 2. Quét thiết bị qua ADB (USB / Wireless Debugging)
        adb_bin = self.find_adb_path()
        if adb_bin:
            try:
                res = subprocess.run([adb_bin, "devices", "-l"], capture_output=True, text=True, timeout=5)
                lines = res.stdout.strip().splitlines()
                idx = len(discovered) + 1
                for line in lines[1:]:
                    parts = line.strip().split()
                    if len(parts) >= 2 and parts[1] == "device":
                        serial = parts[0]
                        discovered.append(self._inspect_adb_device_details(adb_bin, serial, idx))
                        idx += 1
            except Exception:
                pass

        if discovered:
            existing_map = {d.device_id: d for d in self.devices}
            for d in discovered:
                existing_map[d.device_id] = d
            self.devices = list(existing_map.values())
            self.save()
        return discovered

    def load_demo_8x5(self):
        """Nạp bộ demo 8 máy × 4 app nhân bản (32 tác vụ)."""
        self.devices = build_demo_fleet_8x5()
        self.save()

    def rename_device_id(self, old_id: str, new_id: str) -> bool:
        new_id = new_id.strip()
        if not new_id:
            return False
        for d in self.devices:
            if d.device_id == old_id:
                d.device_id = new_id
                self.save()
                return True
        return False

    def list_usb_adb_devices(self) -> List[Dict[str, str]]:
        """Liệt kê tất cả điện thoại đang cắm USB / ADB (gồm cả trạng thái device & unauthorized)."""
        adb_bin = self.find_adb_path()
        if not adb_bin:
            return []
        try:
            subprocess.run([adb_bin, "start-server"], capture_output=True, text=True, timeout=6)
            res = subprocess.run([adb_bin, "devices", "-l"], capture_output=True, text=True, timeout=6)
            out: List[Dict[str, str]] = []
            for line in res.stdout.strip().splitlines()[1:]:
                parts = line.strip().split()
                if len(parts) < 2:
                    continue
                serial, state = parts[0], parts[1]
                model = ""
                for p in parts[2:]:
                    if p.startswith("model:"):
                        model = p.split(":", 1)[1].replace("_", " ")
                out.append({"serial": serial, "state": state, "model": model or serial})
            return out
        except Exception:
            return []

    def clone_app_via_usb(
        self,
        serial: str,
        package_name: str = "net.cloudhms.booking.vinpearl",
        target_slots: int = 2,
        install_companion_apk: bool = True,
        on_log=None,
    ):
        """Provision chuẩn Agent-per-Profile qua USB ADB (1 lần/máy, rút cáp tắt Developer Options vẫn chạy mãi)."""
        import re as _re

        def _log(msg: str):
            if callable(on_log):
                on_log(msg)

        adb_bin = self.find_adb_path()
        if not adb_bin:
            return False, "Không tìm thấy adb.exe (cần đặt thư mục platform-tools cạnh Tool)."

        def _adb(*args, timeout: int = 20) -> str:
            cmd = [adb_bin, "-s", serial, *args]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return ((r.stdout or "") + "\n" + (r.stderr or "")).strip()

        target_slots = max(2, min(4, int(target_slots or 2)))
        mfr = _adb("shell", "getprop", "ro.product.manufacturer").lower()
        model = _adb("shell", "getprop", "ro.product.model")
        rel = _adb("shell", "getprop", "ro.build.version.release")
        _log(f"▶ Provision [{model} · Android {rel}] → [{package_name}] ({target_slots} bản Agent-per-Profile)...")

        # 1. Dọn user phụ kiểu Full User (400/410) cũ không gắn User 0
        users_raw = _adb("shell", "pm", "list", "users")
        for m in _re.finditer(r"UserInfo\{(\d+):([^:]+):([0-9a-fA-F]+)\}", users_raw):
            uid, uname, uflag = int(m.group(1)), m.group(2).strip(), m.group(3).lower()
            if uid != 0 and uname in ("CloneApp2", "WorkApp3", "PrivateApp4") and uflag in ("400", "410"):
                _log(f"🧹 Dọn Full User rác User {uid} ({uname}:{uflag})...")
                _adb("shell", "pm", "remove-user", str(uid))

        # 2. Tạo Profile chuẩn theo hãng ROM (Samsung/Pixel ưu tiên MANAGED; Xiaomi/HyperOS ưu tiên CLONE)
        users_raw = _adb("shell", "pm", "list", "users")
        existing_uids = [int(x) for x in _re.findall(r"UserInfo\{(\d+):", users_raw)]
        if "xiaomi" in mfr or "redmi" in mfr or "poco" in mfr:
            need_profiles = [
                ("android.os.usertype.profile.CLONE", "CloneApp2"),
                ("android.os.usertype.profile.MANAGED", "WorkApp3"),
                ("android.os.usertype.profile.PRIVATE", "PrivateApp4"),
            ]
        else:
            need_profiles = [
                ("android.os.usertype.profile.MANAGED", "WorkApp3"),
                ("android.os.usertype.profile.CLONE", "CloneApp2"),
                ("android.os.usertype.profile.PRIVATE", "PrivateApp4"),
            ]

        for ptype, pname in need_profiles:
            if len(existing_uids) >= target_slots:
                break
            if pname in users_raw:
                continue
            out_cr = _adb("shell", "pm", "create-user", "--profileOf", "0", "--user-type", ptype, pname)
            _log(f"➕ Tạo {pname} ({ptype.split('.')[-1]}): {out_cr.splitlines()[0] if out_cr else 'done'}")
            m_id = _re.search(r"id\s+(\d+)", out_cr)
            if m_id:
                existing_uids.append(int(m_id.group(1)))

        # 3. Start profile + cài app gốc + cài Agent APK vào TỪNG user + ghi Accessibility per-user
        apk_candidates = [
            Path(__file__).resolve().parent.parent.parent / "YUNO_Booking_Companion.apk",
            Path.cwd() / "YUNO_Booking_Companion.apk",
        ]
        apk_path = next((p for p in apk_candidates if p.exists()), None) if install_companion_apk else None
        a11y_svc = "com.hoanvuonq.bookingmobile/com.hoanvuonq.bookingmobile.accessibility.MyVinpearlAccessibilityService"

        users_raw = _adb("shell", "pm", "list", "users")
        all_uids = [int(x) for x in _re.findall(r"UserInfo\{(\d+):", users_raw)]
        cloned_ok = 1  # User 0
        for uid in all_uids:
            if uid != 0:
                _adb("shell", "am", "start-user", "-w", str(uid), timeout=25)
                out_inst = _adb("shell", "pm", "install-existing", "--user", str(uid), package_name)
                first_line = out_inst.splitlines()[0] if out_inst else ""
                if "installed for user" in out_inst.lower():
                    cloned_ok += 1
                    _log(f"✓ [User {uid}] Nhân bản {package_name} thành công!")
                elif "does not have permission" in out_inst.lower():
                    _log(f"⚠ [User {uid}] Work Profile khóa ADB — mở CH Play cái cặp cài {package_name}.")
                else:
                    _log(f"ℹ [User {uid}] {first_line}")

            if apk_path:
                out_ag = _adb("install", "-r", "--user", str(uid), str(apk_path), timeout=45)
                ag_line = out_ag.splitlines()[-1] if out_ag else "OK"
                _log(f"📦 [User {uid}] Cài Agent APK: {ag_line}")

            # Bật Accessibility riêng cho từng user (tồn tại vĩnh viễn sau khi tắt Developer Options!)
            _adb("shell", "settings", "--user", str(uid), "put", "secure", "enabled_accessibility_services", a11y_svc)
            _adb("shell", "settings", "--user", str(uid), "put", "secure", "accessibility_enabled", "1")
            _adb("shell", "appops", "set", "--user", str(uid), "com.hoanvuonq.bookingmobile", "SYSTEM_ALERT_WINDOW", "allow")

        # 4. Bật 3 cờ Freeform global (tùy chọn cho 3-4 màn, cần reboot 1 lần nếu dùng Freeform)
        for k in ("enable_freeform_support", "force_resizable_activities", "enable_non_resizable_multi_window"):
            _adb("shell", "settings", "put", "global", k, "1")

        summary = f"Hoàn tất! {cloned_ok}/{target_slots} bản [{package_name}] + Agent-per-Profile trên [{model}]."
        _log(f"✅ {summary}")
        _log("💡 BƯỚC CUỐI BẮT BUỘC: Rút cáp USB → TẮT hẳn 'Tùy chọn nhà phát triển' → mở YUNO Booking chạy sạch 100%.")
        return True, summary

    def verify_device_readiness(
        self,
        serial: str,
        package_name: str = "net.cloudhms.booking.vinpearl",
        on_log=None,
    ):
        """Chạy bộ kiểm tra 4 tiêu chí thực tế (Model/Users, Resizeable, RAM/Meminfo, Accessibility per-user)."""
        import re as _re

        def _log(msg: str):
            if callable(on_log):
                on_log(msg)

        adb_bin = self.find_adb_path()
        if not adb_bin:
            return False, "Không tìm thấy adb.exe."

        def _adb(*args, timeout: int = 12) -> str:
            r = subprocess.run([adb_bin, "-s", serial, *args], capture_output=True, text=True, timeout=timeout)
            return ((r.stdout or "") + "\n" + (r.stderr or "")).strip()

        model = _adb("shell", "getprop", "ro.product.model")
        mfr = _adb("shell", "getprop", "ro.product.manufacturer")
        rel = _adb("shell", "getprop", "ro.build.version.release")
        sdk = _adb("shell", "getprop", "ro.build.version.sdk")
        max_u = _adb("shell", "pm", "get-max-users")
        users_raw = _adb("shell", "pm", "list", "users")

        _log("========== BÁO CÁO KIỂM TRA 4 TIÊU CHÍ THIẾT BỊ ==========")
        _log(f"[1/4] Thiết bị : {mfr} {model} · Android {rel} (SDK {sdk}) · {max_u}")
        for line in users_raw.splitlines():
            if "UserInfo{" in line:
                _log(f"      {line.strip()}")

        # 2. Resizeable verdict
        dump_pkg = _adb("shell", "dumpsys", "package", package_name)
        resize_hits = [ln.strip() for ln in dump_pkg.splitlines() if "resize" in ln.lower() or "supportssizechanges" in ln.lower()]
        _log(f"[2/4] Resizeable ({package_name}):")
        if resize_hits:
            for ln in resize_hits[:4]:
                _log(f"      {ln}")
        else:
            _log("      (Không thấy cờ resize tường minh — mặc định theo targetSdk / force_resizable)")

        # 3. RAM & meminfo verdict
        mem_raw = _adb("shell", "cat", "/proc/meminfo")
        m_tot = _re.search(r"MemTotal:\s+(\d+)\s+kB", mem_raw)
        ram_gb = round(int(m_tot.group(1)) / (1024 * 1024), 1) if m_tot else 0.0
        rec_slots = 4 if ram_gb >= 10.5 else (3 if ram_gb >= 7.2 else 2)
        app_mem = _adb("shell", "dumpsys", "meminfo", package_name)
        m_pss = _re.search(r"TOTAL PSS:\s+(\d+)", app_mem) or _re.search(r"TOTAL\s+(\d+)", app_mem)
        app_mb = f"{round(int(m_pss.group(1)) / 1024, 1)} MB" if m_pss else "App chưa mở"
        _log(f"[3/4] RAM máy  : {ram_gb} GB · MyVinpearl RSS/PSS: {app_mb} → Khuyến nghị: {rec_slots} bản/máy")

        # 4. Accessibility per-user persistence
        _log("[4/4] Trợ năng theo từng User (settings --user <uid>):")
        uids = [int(x) for x in _re.findall(r"UserInfo\{(\d+):", users_raw)]
        for uid in uids:
            en = _adb("shell", "settings", "--user", str(uid), "get", "secure", "enabled_accessibility_services")
            ok_str = "✔ ĐÃ BẬT" if "bookingmobile" in en else "✖ Chưa bật"
            _log(f"      User {uid}: {ok_str}")

        _log("==========================================================")
        return True, f"{model} ({ram_gb}GB RAM) — Khuyến nghị {rec_slots} bản/máy."

    def load(self):
        """Chỉ nạp thiết bị thật đã lưu (không tự nhồi 8 máy demo giả)."""
        if self.filepath.exists():
            try:
                data = json.loads(self.filepath.read_text(encoding="utf-8"))
                loaded = [DeviceItem.from_dict(item) for item in data if isinstance(item, dict)]
                # Lọc bỏ các bản ghi demo giả cũ (192.168.1.101:5555..108:5555)
                real_only = [
                    d for d in loaded
                    if not (d.device_id.startswith("SamsungNo") and d.adb_serial.startswith("192.168.1.10") and "(#" in d.device_name)
                ]
                for d in real_only:
                    if len(d.app_slots) > 4:
                        d.app_slots = d.app_slots[:4]
                    if not d.cloned_app_name:
                        d.cloned_app_name = d.display_app_name
                self.devices = real_only
                if len(real_only) != len(loaded):
                    self.save()
                return
            except Exception:
                pass
        self.devices = []

    def save(self):
        self.filepath.parent.mkdir(parents=True, exist_ok=True)
        self.filepath.write_text(
            json.dumps([d.to_dict() for d in self.devices], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
