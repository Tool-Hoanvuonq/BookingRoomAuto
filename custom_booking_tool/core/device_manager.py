import json
from pathlib import Path
from typing import List, Optional
from models.device import DeviceItem
from core.config import settings


class DeviceManager:
    """Quản lý danh sách thiết bị và môi trường máy ảo/USB."""

    def __init__(self, filepath: Optional[Path] = None):
        self.filepath = filepath or (settings.DATA_DIR / "devices.json")
        self.devices: List[DeviceItem] = []
        self.load()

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
        self.devices = [
            DeviceItem(
                device_id="emulator-5554",
                device_name="Pixel 7 (Emulator)",
                os_type="Android 13 (API 33)",
                proxy_ip="103.90.224.18 (VN - Hà Nội)",
                bypass_status="Đã bypass (Integrity OK)",
                sync_status="Đồng bộ bình thường",
                status="Online",
                is_active=True
            ),
            DeviceItem(
                device_id="usb-samsung-s22",
                device_name="Samsung S22 (USB)",
                os_type="Android 14",
                proxy_ip="103.90.224.19 (VN - HCM)",
                bypass_status="Đã bypass (Integrity OK)",
                sync_status="Đồng bộ bình thường",
                status="Online",
                is_active=False
            ),
            DeviceItem(
                device_id="sim-iphone-12",
                device_name="iPhone 12 (Simulator)",
                os_type="iOS 17.2",
                proxy_ip="Direct (No Proxy)",
                bypass_status="Bypass OK",
                sync_status="Chờ kết nối",
                status="Offline",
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
