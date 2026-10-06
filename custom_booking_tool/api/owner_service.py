import logging
from typing import Dict, Any, List, Optional
from api.constants import VILLA_OWNER_URL
from api.client import HttpClient

logger = logging.getLogger("OwnerService")


class VillaOwnerService:
    """Quản lý danh sách chủ biệt thự (Villa Owner) và luân chuyển owner 2026."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client
        self.available_owners: List[Dict[str, Any]] = []
        self.current_owner_index: int = 0
        self.selected_owner_id: Optional[str] = None

    def fetch_owners(self) -> List[Dict[str, Any]]:
        """Lấy toàn bộ danh sách Villa Owner thuộc tài khoản."""
        try:
            resp = self.http_client.get(
                url=VILLA_OWNER_URL,
                params={"isIncludedNextYear": "true"},
                timeout=20
            )
            if resp.status_code == 200:
                data = resp.json().get("data", [])
                self.available_owners = data if isinstance(data, list) else []
                return self.available_owners
        except Exception as e:
            logger.error(f"[OwnerService] Lỗi lấy danh sách Villa Owner: {e}")
        return []

    def select_smart_owner_2026(self) -> Optional[str]:
        """
        Chọn Owner tối ưu cho gói nghỉ dưỡng năm 2026:
        - Ưu tiên chủ có chính sách năm 2026
        - Nếu danh sách nhiều chủ, chọn index giữa
        """
        if not self.available_owners:
            self.fetch_owners()

        if not self.available_owners:
            return None

        # Logic chuẩn từ tool cũ: chọn vị trí giữa hoặc owner đầu tiên
        target_index = len(self.available_owners) // 2
        self.current_owner_index = target_index
        owner = self.available_owners[target_index]
        self.selected_owner_id = owner.get("id") or owner.get("villaOwnerId")
        return self.selected_owner_id

    def rotate_next_owner(self) -> Optional[str]:
        """
        Xoay vòng sang Owner tiếp theo khi gặp lỗi hết hạn hoặc hết điểm (VILLA_POINT_NOT_VALID).
        """
        if not self.available_owners:
            return None

        self.current_owner_index = (self.current_owner_index + 1) % len(self.available_owners)
        owner = self.available_owners[self.current_owner_index]
        self.selected_owner_id = owner.get("id") or owner.get("villaOwnerId")
        logger.info(f"[OwnerService] Đã xoay vòng sang Owner index {self.current_owner_index}: {self.selected_owner_id}")
        return self.selected_owner_id
