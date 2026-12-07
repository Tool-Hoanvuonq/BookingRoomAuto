from dataclasses import dataclass, field
from typing import Dict, Any, List


@dataclass
class AppSlotItem:
    """Một bản app MyVinpearl (gốc hoặc nhân bản) bên trong 1 thiết bị Android."""
    slot_index: int
    label: str                  # VD: "Tác vụ 1 (App Gốc)"
    space_name: str             # VD: "Main (User 0)", "Secure Folder", "Work Profile (Island)"
    package_name: str = "net.cloudhms.booking.vinpearl"
    android_user_id: int = 0
    assigned_account: str = ""
    status: str = "Sẵn sàng"    # "Sẵn sàng", "Đang săn", "Đang chốt", "Hoàn tất", "Offline"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "slot_index": self.slot_index,
            "label": self.label,
            "space_name": self.space_name,
            "package_name": self.package_name,
            "android_user_id": self.android_user_id,
            "assigned_account": self.assigned_account,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "AppSlotItem":
        return cls(
            slot_index=int(d.get("slot_index", 1)),
            label=str(d.get("label", "Tác vụ 1")),
            space_name=str(d.get("space_name", "Main (User 0)")),
            package_name=str(d.get("package_name", "net.cloudhms.booking.vinpearl")),
            android_user_id=int(d.get("android_user_id", 0)),
            assigned_account=str(d.get("assigned_account", "")),
            status=str(d.get("status", "Sẵn sàng")),
        )


@dataclass
class DeviceItem:
    """Mô hình thiết bị điện thoại quản lý đa app nhân bản & kết nối Bridge Server."""
    device_id: str                          # ID tự đặt: SamsungNo1, SamsungNo2...
    device_name: str                        # Tên thiết bị: Samsung Galaxy S23 Ultra
    os_type: str = "Android 14"
    proxy_ip: str = "192.168.1.101"
    bypass_status: str = "Play Integrity OK"
    sync_status: str = "Đã kết nối (LAN 8ms)"
    status: str = "Online"                  # "Online", "Offline", "Busy"
    is_active: bool = False
    screen_state: str = "Đã mở khóa"        # "Đã mở khóa" | "Màn hình khóa"
    bridge_connected: bool = True
    accessibility_ok: bool = True
    battery_pct: int = 95
    adb_serial: str = ""
    cloned_app_name: str = ""
    cloned_package: str = ""
    app_slots: List[AppSlotItem] = field(default_factory=list)
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def cloned_app_count(self) -> int:
        return len(self.app_slots)

    @property
    def installed_app_count(self) -> int:
        return sum(1 for s in self.app_slots if "chưa cài" not in (s.status or "").lower())

    @property
    def display_app_name(self) -> str:
        if self.cloned_app_name:
            return self.cloned_app_name
        pkg = self.cloned_package or (self.app_slots[0].package_name if self.app_slots else "")
        if pkg == "net.cloudhms.booking.vinpearl":
            return "MyVinpearl"
        if pkg == "com.facebook.katana":
            return "Facebook"
        if pkg:
            return pkg.split(".")[-1].capitalize()
        return "MyVinpearl"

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
            "screen_state": self.screen_state,
            "bridge_connected": self.bridge_connected,
            "accessibility_ok": self.accessibility_ok,
            "battery_pct": self.battery_pct,
            "adb_serial": self.adb_serial,
            "cloned_app_name": self.cloned_app_name,
            "cloned_package": self.cloned_package,
            "app_slots": [s.to_dict() for s in self.app_slots],
            "extra": self.extra,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "DeviceItem":
        raw_slots = data.get("app_slots") or []
        slots = [AppSlotItem.from_dict(s) for s in raw_slots if isinstance(s, dict)]
        pkg = str(data.get("cloned_package") or (slots[0].package_name if slots else "net.cloudhms.booking.vinpearl"))
        app_name = str(data.get("cloned_app_name") or "MyVinpearl")
        if not slots:
            installed_cnt = int(data.get("installed_slots") or 0)
            total_cnt = max(4, int(data.get("total_slots") or 4))
            space_names = ["Main Profile (User 0)", "Clone Profile", "Work Profile", "Private Space"]
            slots = [
                AppSlotItem(
                    slot_index=i + 1,
                    label=f"App {i + 1} · {app_name}",
                    space_name=space_names[i] if i < len(space_names) else f"Profile #{i + 1}",
                    package_name=pkg,
                    android_user_id=0 if i == 0 else i * 10,
                    status="Sẵn sàng" if i < installed_cnt else "Chưa cài",
                )
                for i in range(total_cnt)
            ]
        return cls(
            device_id=data.get("device_id", ""),
            device_name=data.get("device_name", ""),
            os_type=data.get("os_type", "Android 14"),
            proxy_ip=data.get("proxy_ip", "LAN Wi-Fi"),
            bypass_status=data.get("bypass_status", "Play Integrity OK"),
            sync_status=data.get("sync_status", "Đã kết nối"),
            status=data.get("status", "Online"),
            is_active=data.get("is_active", False),
            screen_state=data.get("screen_state", "Đã mở khóa"),
            bridge_connected=bool(data.get("bridge_connected", data.get("status") == "Online")),
            accessibility_ok=bool(data.get("accessibility_ok", True)),
            battery_pct=int(data.get("battery_pct", 90)),
            adb_serial=str(data.get("adb_serial", "")),
            cloned_app_name=app_name,
            cloned_package=pkg,
            app_slots=slots,
            extra=data.get("extra", {}),
        )
