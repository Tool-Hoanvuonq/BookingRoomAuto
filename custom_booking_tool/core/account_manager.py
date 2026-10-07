import json
import logging
from pathlib import Path
from typing import List, Dict, Optional, Callable
from datetime import datetime
from models.account import UserAccount
from core.config import settings
from api.auth_service import AuthService
from api.owner_service import VillaOwnerService

logger = logging.getLogger("AccountManager")


class AccountManager:
    """Quản lý danh sách đa tài khoản (Multi-Account Manager)."""

    def __init__(self, data_file: Optional[Path] = None):
        self.data_file = data_file or (settings.DATA_DIR / "accounts.json")
        self.accounts: List[UserAccount] = []
        self.load_accounts()

    def load_accounts(self) -> List[UserAccount]:
        """Đọc danh sách tài khoản từ file lưu trữ."""
        if not self.data_file.exists():
            # Khởi tạo mặc định với tài khoản trong config nếu chưa có
            default_acc = UserAccount(
                username=settings.DEFAULT_USERNAME,
                password=settings.DEFAULT_PASSWORD,
                display_name="Thuy (Chính)",
                villa_owner_id=settings.DEFAULT_VILLA_OWNER_ID,
                is_active=True
            )
            self.accounts = [default_acc]
            self.save_accounts()
            return self.accounts

        try:
            with open(self.data_file, "r", encoding="utf-8") as f:
                raw_list = json.load(f)
            self.accounts = [UserAccount.from_dict(item) for item in raw_list]
            if not any(a.is_active for a in self.accounts) and self.accounts:
                self.accounts[0].is_active = True
        except Exception as e:
            logger.error(f"[AccountManager] Lỗi đọc accounts.json: {e}")
            self.accounts = []

        return self.accounts

    def save_accounts(self):
        """Lưu danh sách tài khoản ra file JSON."""
        try:
            self.data_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.data_file, "w", encoding="utf-8") as f:
                json.dump([a.to_dict() for a in self.accounts], f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"[AccountManager] Lỗi lưu accounts.json: {e}")

    def add_account(
        self,
        username: str,
        password: str = "",
        display_name: str = "",
        note: str = "",
        villa_owner_id: str = ""
    ) -> UserAccount:
        """Thêm tài khoản mới hoặc cập nhật nếu đã tồn tại."""
        for acc in self.accounts:
            if acc.username.strip().lower() == username.strip().lower():
                if password:
                    acc.password = password
                if display_name:
                    acc.display_name = display_name
                if note:
                    acc.note = note
                if villa_owner_id:
                    acc.villa_owner_id = villa_owner_id
                self.save_accounts()
                return acc

        is_first = (len(self.accounts) == 0)
        new_acc = UserAccount(
            username=username.strip(),
            password=password,
            display_name=display_name or username.strip(),
            note=note,
            villa_owner_id=villa_owner_id,
            is_active=is_first
        )
        self.accounts.append(new_acc)
        self.save_accounts()
        return new_acc

    def remove_account(self, username: str) -> bool:
        """Xóa tài khoản khỏi danh sách."""
        initial_len = len(self.accounts)
        self.accounts = [a for a in self.accounts if a.username.strip().lower() != username.strip().lower()]
        if len(self.accounts) < initial_len:
            if not any(a.is_active for a in self.accounts) and self.accounts:
                self.accounts[0].is_active = True
            self.save_accounts()
            return True
        return False

    def get_active_account(self) -> Optional[UserAccount]:
        """Lấy tài khoản đang được chọn làm hoạt động."""
        for a in self.accounts:
            if a.is_active:
                return a
        if self.accounts:
            self.accounts[0].is_active = True
            return self.accounts[0]
        return None

    def set_active_account(self, username: str) -> Optional[UserAccount]:
        """Chọn 1 tài khoản làm active."""
        target = None
        for a in self.accounts:
            if a.username.strip().lower() == username.strip().lower():
                a.is_active = True
                target = a
            else:
                a.is_active = False
        self.save_accounts()
        return target

    def login_account(
        self,
        account: UserAccount,
        auth_service: AuthService,
        owner_service: Optional[VillaOwnerService] = None
    ) -> bool:
        """Thực hiện đăng nhập cho 1 tài khoản cụ thể."""
        if not account.username or not account.password:
            account.status = "Thiếu mật khẩu"
            self.save_accounts()
            return False

        account.status = "Đang đăng nhập..."
        ok, msg, tokens = auth_service.login(account.username, account.password)
        if ok:
            account.token = tokens.get("access_token", "")
            account.refresh_token = tokens.get("refresh_token", "")
            account.vin3s_token = tokens.get("vin3s_token", "")
            account.user_id = tokens.get("user_id", "")
            account.extra["vin3s_token"] = tokens.get("vin3s_token", "")
            account.extra["user_id"] = tokens.get("user_id", "")
            account.status = "Đã đăng nhập"
            account.last_login = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if owner_service:
                detected_owner = owner_service.select_smart_owner_2026()
                if detected_owner:
                    account.villa_owner_id = detected_owner

            self.save_accounts()
            return True
        else:
            account.status = f"Lỗi: {msg}"
            self.save_accounts()
            return False
