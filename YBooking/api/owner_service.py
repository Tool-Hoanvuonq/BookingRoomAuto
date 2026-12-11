import logging
from typing import Dict, Any, List, Optional
from api.constants import VILLA_OWNER_URL, VILLA_OWNER_ALLOTMENTS_URL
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

    def fetch_property_allotments(self, property_id: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Lấy trực tiếp quỹ phòng allotment của chủ Villa theo propertyId (từ APK MyVinpearl)."""
        try:
            url = VILLA_OWNER_ALLOTMENTS_URL.format(property_id=property_id)
            resp = self.http_client.get(url=url, params=params or {}, timeout=15)
            if resp.status_code == 200:
                data = resp.json().get("data", [])
                return data if isinstance(data, list) else []
        except Exception as e:
            logger.error(f"[OwnerService] Lỗi lấy villa-owner allotments ({property_id}): {e}")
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

    def select_owner_for_year(self, target_year: Optional[int] = None) -> Optional[str]:
        """Chọn Villa Owner khớp năm check-in (validYear) và còn điểm."""
        if not self.available_owners:
            self.fetch_owners()
        if not self.available_owners:
            return None
        if target_year is not None:
            for idx, o in enumerate(self.available_owners):
                if isinstance(o, dict) and o.get("validYear") == target_year:
                    self.current_owner_index = idx
                    self.selected_owner_id = o.get("villaOwnerId") or o.get("id")
                    return self.selected_owner_id
        return self.select_smart_owner_2026()

    @staticmethod
    def extract_points_from_owners(owners: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Tổng hợp điểm Villa Owner thực tế (annualPoint - usedPoint) và hồ sơ villaOwnerPersonInfo."""
        total_points = 0
        details = []
        by_year = {}
        person_info = {}

        for o in owners or []:
            if not isinstance(o, dict):
                continue
            oid = o.get("villaOwnerId") or o.get("id") or ""
            yr = o.get("validYear")
            if "annualPoint" in o:
                ann = int(float(o.get("annualPoint") or 0))
                used = int(float(o.get("usedPoint") or 0))
                pts = max(0, ann - used)
            else:
                pts = int(float(o.get("remainingPoint") or o.get("availablePoint") or o.get("point") or 0))

            total_points += pts
            if yr:
                by_year[str(yr)] = by_year.get(str(yr), 0) + pts
            details.append({"id": oid, "year": yr, "points": pts, "contract": o.get("contractNumber", "")})

            if not person_info and isinstance(o.get("villaOwnerPersonInfo"), dict):
                pi = o["villaOwnerPersonInfo"]
                person_info = {
                    "first_name": str(pi.get("firstName") or "").strip(),
                    "last_name": str(pi.get("lastName") or "").strip(),
                    "email": str(pi.get("email") or "").strip(),
                    "phone": str(pi.get("phone") or "").strip(),
                }

        return {
            "total_points": total_points,
            "owner_count": len(details),
            "by_year": by_year,
            "details": details,
            "person_info": person_info,
        }
