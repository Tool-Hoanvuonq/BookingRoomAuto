from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class UserAccount:
    """Định nghĩa mô hình tài khoản người dùng trong hệ thống quản lý đa tài khoản."""
    username: str
    password: str = ""
    display_name: str = ""
    token: str = ""
    refresh_token: str = ""
    villa_owner_id: str = ""
    status: str = "Chưa đăng nhập"  # "Đã đăng nhập", "Chưa đăng nhập", "Lỗi", "Hết hạn"
    last_login: str = ""
    is_active: bool = False
    extra: Dict[str, Any] = field(default_factory=dict)

    @property
    def access_token(self) -> str:
        return self.token

    @access_token.setter
    def access_token(self, val: str):
        self.token = val

    def to_dict(self) -> Dict[str, Any]:
        return {
            "username": self.username,
            "password": self.password,
            "display_name": self.display_name or self.username,
            "token": self.token,
            "refresh_token": self.refresh_token,
            "villa_owner_id": self.villa_owner_id,
            "status": self.status,
            "last_login": self.last_login,
            "is_active": self.is_active,
            "extra": self.extra
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserAccount":
        return cls(
            username=data.get("username", ""),
            password=data.get("password", ""),
            display_name=data.get("display_name", ""),
            token=data.get("token", ""),
            refresh_token=data.get("refresh_token", ""),
            villa_owner_id=data.get("villa_owner_id", ""),
            status=data.get("status", "Chưa đăng nhập"),
            last_login=data.get("last_login", ""),
            is_active=data.get("is_active", False),
            extra=data.get("extra", {})
        )
