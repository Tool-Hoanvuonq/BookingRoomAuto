from dataclasses import dataclass, field
from typing import Dict, Any, Optional


@dataclass
class DeviceItem:
    """Mô hình thiết bị và môi trường mô phỏng/kết nối."""
    device_id: str
    device_name: str  # Ví dụ: Pixel 7 (Emulator), Samsung S22 (USB), iPhone 12 (Simulator)
    os_type: str = "Android 13 (API 33)"
    proxy_ip: str = "103.90.224.18 (VN - Hà Nội)"
    bypass_status: str = "Đã bypass (Integrity OK)"
    sync_status: str = "Đồng bộ bình thường"
    status: str = "Online"  # "Online", "Offline", "Busy"
    is_active: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "device_id": self.device_id,
            "device_name": self.device_name,
            "os_type": self.os_type,
            "proxy_ip": self.proxy_ip,
            "bypass_status": self.bypass_status,
            "sync_status": self.sync_status,
            "status": self.status,
            "is_active": self.is_active,
            "extra": self.extra
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeviceItem":
        return cls(
            device_id=data.get("device_id", ""),
            device_name=data.get("device_name", ""),
            os_type=data.get("os_type", "Android 13"),
            proxy_ip=data.get("proxy_ip", "103.90.224.18 (VN)"),
            bypass_status=data.get("bypass_status", "Đã bypass (Integrity OK)"),
            sync_status=data.get("sync_status", "Đồng bộ bình thường"),
            status=data.get("status", "Online"),
            is_active=data.get("is_active", False),
            extra=data.get("extra", {})
        )
