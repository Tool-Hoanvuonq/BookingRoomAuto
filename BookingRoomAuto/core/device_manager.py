import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import List, Optional, Tuple
from models.device import DeviceItem
from core.config import settings


class DeviceManager:
    """Quản lý danh sách thiết bị thật (ADB USB / Giả lập) và hồ sơ thiết bị di động ảo."""

    def __init__(self, filepath: Optional[Path] = None):
        self.filepath = filepath or (settings.DATA_DIR / "devices.json")
        self.devices: List[DeviceItem] = []
        self.adb_path: Optional[str] = self.find_adb_path()
        self.load()

    @staticmethod
    def find_adb_path() -> Optional[str]:
        """Tự động phát hiện đường dẫn thực thi adb.exe từ PATH, Android SDK và các trình giả lập."""
        # 1. Kiểm tra adb đi kèm trong thư mục tools/platform-tools
        bundled_adb = settings.BASE_DIR / "tools" / "platform-tools" / "adb.exe"
        if bundled_adb.is_file():
            return str(bundled_adb)

        # 2. Kiểm tra PATH hệ thống
        adb_in_path = shutil.which("adb")
        if adb_in_path:
            return adb_in_path

        # 3. Kiểm tra các vị trí phổ biến trên Windows
        candidates = [
            os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
            r"C:\LDPlayer\LDPlayer9\adb.exe",
            r"C:\LDPlayer\LDPlayer4.0\adb.exe",
            r"C:\Program Files\Nox\bin\nox_adb.exe",
            r"C:\Program Files (x86)\Nox\bin\nox_adb.exe",
            r"C:\Program Files\BlueStacks_nxt\HD-Adb.exe",
            r"C:\Program Files (x86)\BlueStacks\HD-Adb.exe"
        ]
        for p in candidates:
            if os.path.isfile(p):
                return p
        return None

    def scan_adb_devices(self) -> List[DeviceItem]:
        """Quét và nhận diện tự động các thiết bị Android / Giả lập LDPlayer / Nox đang kết nối qua ADB."""
        adb_bin = self.find_adb_path()
        if not adb_bin:
            return []

        discovered: List[DeviceItem] = []
        try:
            res = subprocess.run([adb_bin, "devices", "-l"], capture_output=True, text=True, timeout=5)
            lines = res.stdout.strip().splitlines()
            for line in lines[1:]:
                line = line.strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) >= 2:
                    serial = parts[0]
                    state = parts[1]  # 'device', 'unauthorized', 'offline'

                    model = "Android Device"
                    for part in parts[2:]:
                        if part.startswith("model:"):
                            model = part.split(":", 1)[1].replace("_", " ")
                        elif part.startswith("device:"):
                            if model == "Android Device":
                                model = part.split(":", 1)[1]

                    os_ver = "Android 14"
                    if state == "device":
                        try:
                            prop_res = subprocess.run(
                                [adb_bin, "-s", serial, "shell", "getprop", "ro.build.version.release"],
                                capture_output=True, text=True, timeout=2
                            )
                            if prop_res.stdout.strip():
                                os_ver = f"Android {prop_res.stdout.strip()}"
                        except Exception:
                            pass

                    is_emu = ("emulator" in serial or "127.0.0.1" in serial or "5555" in serial)
                    dev_type_label = "LDPlayer / Emulator" if is_emu else "USB Phone"
                    status_str = "Online" if state == "device" else ("Chưa cấp quyền" if state == "unauthorized" else "Offline")

                    dev_item = DeviceItem(
                        device_id=serial,
                        device_name=f"{model} ({dev_type_label})",
                        os_type=os_ver,
                        proxy_ip="Direct (USB / ADB)",
                        bypass_status="Đã bypass (App Vinpearl)" if state == "device" else "Cần bật USB Debugging",
                        sync_status="Sẵn sàng đồng bộ" if state == "device" else "Chờ cấp quyền",
                        status=status_str,
                        is_active=False
                    )
                    discovered.append(dev_item)
        except Exception:
            pass

        return discovered

    def sync_devices(self) -> Tuple[int, int]:
        """Đồng bộ thiết bị thật qua ADB vào danh sách quản lý. Trả về (online_count, total_count)."""
        real_devs = self.scan_adb_devices()
        if real_devs:
            # Ưu tiên đưa thiết bị thật vào đầu danh sách
            existing_ids = {d.device_id for d in real_devs}
            merged = list(real_devs)
            for old_d in self.devices:
                if old_d.device_id not in existing_ids:
                    merged.append(old_d)
            self.devices = merged
            if not any(d.is_active for d in self.devices) and self.devices:
                self.devices[0].is_active = True
            self.save()
        
        online = sum(1 for d in self.devices if d.status == "Online")
        return online, len(self.devices)

    def load(self):
        if self.filepath.exists():
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.devices = [DeviceItem.from_dict(d) for d in data]
            except Exception:
                self._load_defaults()
        else:
            self._load_defaults()

    def _load_defaults(self):
        # Kiểm tra trước xem có thiết bị ADB thật nào không
        real_devs = self.scan_adb_devices()
        if real_devs:
            self.devices = real_devs
            self.devices[0].is_active = True
        else:
            self.devices = [
                DeviceItem(
                    device_id="virtual-vinpearl-01",
                    device_name="Samsung S24 Ultra (Virtual Profile)",
                    os_type="Android 14 (VinHMS/5.4.7)",
                    proxy_ip="Direct (No Proxy)",
                    bypass_status="Đã bypass (Integrity OK)",
                    sync_status="Sẵn sàng",
                    status="Online",
                    is_active=True
                ),
                DeviceItem(
                    device_id="virtual-vinpearl-02",
                    device_name="Pixel 8 Pro (Virtual Profile)",
                    os_type="Android 14 (VinHMS/5.4.7)",
                    proxy_ip="103.90.224.18 (VN)",
                    bypass_status="Đã bypass (Integrity OK)",
                    sync_status="Sẵn sàng",
                    status="Online",
                    is_active=False
                )
            ]
        self.save()

    def save(self):
        try:
            self.filepath.parent.mkdir(parents=True, exist_ok=True)
            with open(self.filepath, "w", encoding="utf-8") as f:
                json.dump([d.to_dict() for d in self.devices], f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def get_active_device(self) -> Optional[DeviceItem]:
        for d in self.devices:
            if d.is_active:
                return d
        if self.devices:
            self.devices[0].is_active = True
            return self.devices[0]
        return None

    def set_active_device(self, device_id: str) -> Optional[DeviceItem]:
        target = None
        for d in self.devices:
            if d.device_id == device_id:
                d.is_active = True
                target = d
            else:
                d.is_active = False
        self.save()
        return target

    def add_device(self, device: DeviceItem):
        for d in self.devices:
            if d.device_id == device.device_id:
                d.device_name = device.device_name
                d.os_type = device.os_type
                d.proxy_ip = device.proxy_ip
                d.status = device.status
                self.save()
                return
        self.devices.append(device)
        self.save()

    def remove_device(self, device_id: str):
        self.devices = [d for d in self.devices if d.device_id != device_id]
        if self.devices and not any(d.is_active for d in self.devices):
            self.devices[0].is_active = True
        self.save()
