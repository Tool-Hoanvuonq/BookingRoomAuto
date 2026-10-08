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
    return {
        "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
        "x-device-model": "Redmi 23078RKD5C",
        "X-App-Platform": "android",
        "X-Distribution-Channel": "VE_ANDROID",
        "x-app-version": "6.2.2",
        "x-device-os-version": "9",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
    }


def get_base_ios_headers() -> Dict[str, str]:
    return {
        # Nhóm headers định danh phiên bản iOS chuẩn
        "User-Agent": "MyVinpearl/1 CFNetwork/3860.700.1 Darwin/25.6.0",
        "x-app-version": "6.2.2",
        "x-os-version": "26.6.1",
        "x-platform": "ios",
        "x-app-platform": "ios",
        "x-bundle-id": "net.cloudhms.booking.vinpearl",
        "x-device-model": "iPhone17,2",
        
        # Nhóm headers chuẩn cho API request
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "vi-VN,vi;q=0.9",
        "Accept-Encoding": "gzip, deflate, br"
    }

