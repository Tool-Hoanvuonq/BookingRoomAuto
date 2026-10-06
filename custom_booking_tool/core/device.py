import hashlib
import platform
import uuid
from typing import Dict


def get_device_info() -> Dict[str, str]:
    """Lấy thông tin định danh phần cứng của thiết bị."""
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
    """Tạo Headers chuẩn giả lập Android App Vinpearl."""
    return {
        "User-Agent": "Mozilla/5.0 (Linux; Android 13; SM-S918B Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Mobile Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
        "Content-Type": "application/json; charset=UTF-8",
        "Origin": "https://vinpearl.com",
        "Referer": "https://vinpearl.com/",
        "X-App-Platform": "android",
        "X-Distribution-Channel": "VE_ANDROID"
    }
