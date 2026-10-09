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
        "Platform": "Android",
        "App-Version": "6.2.2",
        "Os-Version": "14",
        "Device-Model": "Redmi 23078RKD5C",
        "Bundle-Id": "net.cloudhms.booking.vinpearl",
        "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
        "x-device-model": "Redmi 23078RKD5C",
        "X-App-Platform": "android",
        "X-Distribution-Channel": "VE_ANDROID",
        "x-app-version": "6.2.2",
        "x-device-os-version": "14",
        "Accept": "application/json",
        "Content-Type": "application/json; charset=UTF-8",
        "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
    }


def get_base_ios_headers() -> Dict[str, str]:
    return {
        # CloudHMS Mobile Gateway Required Headers
        "Platform": "iOS",
        "App-Version": "6.2.2",
        "Os-Version": "18.0",
        "Device-Model": "iPhone16,1",
        "Bundle-Id": "net.cloudhms.booking.vinpearl",
        "User-Agent": "MyVinpearl/6.2.2 (net.cloudhms.booking.vinpearl; build:1; iOS 18.0)",
        
        # Lowercase / x- prefix headers compatibility
        "x-app-version": "6.2.2",
        "x-os-version": "18.0",
        "x-platform": "ios",
        "x-app-platform": "ios",
        "x-bundle-id": "net.cloudhms.booking.vinpearl",
        "x-device-model": "iPhone16,1",
        
        # Standard content & encoding headers
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Accept-Language": "vi-VN,vi;q=0.9",
        "Accept-Encoding": "gzip, deflate, br"
    }

