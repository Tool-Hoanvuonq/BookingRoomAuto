import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from api.constants import IDENTITY_LOGIN_URL
from api.client import HttpClient
from core.config import settings

logger = logging.getLogger("AuthService")


class AuthService:
    """Xử lý xác thực người dùng và lưu trữ Token phiên làm việc."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client
        self.cache_path: Path = settings.TOKEN_CACHE_FILE
        self.user_data: Dict[str, Any] = {}

    def login(self, username: str, password: str) -> Tuple[bool, str, Dict[str, Any]]:
        """
        Đăng nhập vào hệ thống Identity của Vinpearl.
        Trả về (thành công, thông báo lỗi/thành công, dữ liệu token).
        """
        import uuid
        import secrets

        # Sinh deviceId 64 ký tự hex nếu chưa có
        device_id = secrets.token_hex(32)

        payload = {
            "channel": 3,
            "username": username,
            "password": password,
            "deviceId": device_id,
            "gdpr_optin": True,
            "organization_code": "vinpearl",
            "appPlatform": "android",
            "appVersion": "6.2.2"
        }

        try:
            resp = self.http_client.post(
                url=IDENTITY_LOGIN_URL,
                json=payload,
                headers=self.http_client.base_headers,
                timeout=20
            )

            if resp.status_code != 200:
                err_msg = f"HTTP {resp.status_code}: {resp.text[:120]}"
                return False, err_msg, {}

            res_json = resp.json()
            data = res_json.get("data")
            if not data:
                return False, res_json.get("message", "Không nhận được dữ liệu phiên đăng nhập."), {}

            tokens = {
                "access_token": data.get("accessToken"),
                "refresh_token": data.get("refreshToken"),
                "vin3s_token": data.get("vin3sToken"),
                "vin3s_refresh_token": data.get("vin3sRefreshToken"),
                "user_id": data.get("userId") or data.get("userID"),
                "vg_id": data.get("vgId") or data.get("vgID"),
                "villa_owner_id": data.get("villaOwnerId") or data.get("ownerId"),
                "api_profile": {
                    "first_name": data.get("firstName") or data.get("givenName") or "",
                    "last_name": data.get("lastName") or data.get("familyName") or "",
                    "full_name": data.get("fullName") or data.get("name") or "",
                    "email": data.get("email") or username,
                    "phone": data.get("phoneNumber") or data.get("phone") or data.get("mobile") or "",
                },
            }

            self.user_data = tokens
            self.http_client.set_tokens(tokens["access_token"], tokens["vin3s_token"])
            self.save_cache(tokens)

            return True, "Đăng nhập thành công!", tokens

        except Exception as e:
            logger.error(f"[Auth] Lỗi đăng nhập: {e}")
            return False, str(e), {}

    def save_cache(self, token_data: Dict[str, Any]):
        """Lưu trữ token vào file JSON cache."""
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.cache_path, "w", encoding="utf-8") as f:
                json.dump(token_data, f, indent=2)
        except Exception as e:
            logger.warning(f"[Auth] Không thể lưu cache token: {e}")

    def load_cache(self) -> Optional[Dict[str, Any]]:
        """Nạp token từ cache nếu có."""
        if not self.cache_path.exists():
            return None
        try:
            with open(self.cache_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data.get("access_token"):
                    self.user_data = data
                    self.http_client.set_tokens(data.get("access_token"), data.get("vin3s_token"))
                    return data
        except Exception as e:
            logger.warning(f"[Auth] Lỗi đọc file cache token: {e}")
        return None
