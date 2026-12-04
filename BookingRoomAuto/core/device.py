import hashlib
import platform
import uuid
from typing import Dict


def get_device_info() -> Dict[str, str]:
    try:
        node_id = str(uuid.getnode())
        sys_str = f"{platform.node()}-{platform.machine()}-{platform.processor()}-{node_id}"
        hw_id = hashlib.md5(sys_str.encode()).hexdigest().upper()
        return {
            "hardware_id": hw_id,
            "device_name": platform.node(),
            "os_version": f"{platform.system()} {platform.release()}",
            "processor": platform.processor() or platform.machine(),
            "mac_node": f"{node_id[:6]}...{node_id[-4:]}"
        }
    except Exception:
        return {
            "hardware_id": "DEFAULT-HW-ID",
            "device_name": "Local-PC",
            "os_version": "Windows 64-bit",
            "processor": "x86_64",
            "mac_node": "N/A"
        }


def get_base_android_headers() -> Dict[str, str]:
    """Headers chuẩn Mobile Vinpearl Android v6.2.2 khớp 100% với Redfinger SM-S928U1 (Android 15)."""
    return {
        "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2 (Build 2011261968; Android 15; SM-S928U1)",
        "X-App-Platform": "android",
        "X-App-Version": "6.2.2",
        "X-Distribution-Channel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
        "X-Device-Model": "SM-S928U1",
        "X-OS-Version": "15",
        "Accept-Language": "vi-VN,vi;q=0.9",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept-Encoding": "gzip, deflate, br"
    }


def get_base_ios_headers() -> Dict[str, str]:
    """Headers chuẩn Mobile Vinpearl iOS v6.2.2 (iPhone 16 Pro Max)."""
    return {
        "User-Agent": "MyVinpearl/6.2.2 (net.cloudhms.booking.vinpearl; build:622; iOS 18.0)",
        "X-App-Platform": "ios",
        "X-Device-Model": "iPhone 16 Pro Max",
        "Accept-Language": "vi-VN,vi;q=0.9",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept-Encoding": "gzip, deflate, br"
    }

