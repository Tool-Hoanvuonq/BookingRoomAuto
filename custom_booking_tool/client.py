import time
import json
import logging
import requests
from typing import Dict, Any, Optional, List, Tuple
from pathlib import Path

# Setup Logger
logger = logging.getLogger("VinpearlClient")

class VinpearlAPIClient:
    """Client giao tiếp với hệ thống Vinpearl Backend & CloudHMS API."""
    
    BASE_IDENTITY_URL = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
    BASE_HMS_URL = "https://premium-api.product.cloudhms.io/mobile-vinpearl"
    
    def __init__(self, token_cache_path: Optional[Path] = None):
        self.token_cache_path = token_cache_path
        self.session = requests.Session()
        
        # Default Headers giả lập iOS App 6.2.2 CloudHMS
        self.base_headers = {
            "Platform": "iOS",
            "App-Version": "6.2.2",
            "Os-Version": "18.0",
            "Device-Model": "iPhone16,1",
            "Bundle-Id": "net.cloudhms.booking.vinpearl",
            "User-Agent": "MyVinpearl/6.2.2 (net.cloudhms.booking.vinpearl; build:1; iOS 18.0)",
            "Accept": "application/json",
            "Accept-Language": "vi-VN,vi;q=0.9",
            "Content-Type": "application/json",
            "x-app-platform": "ios",
            "x-device-model": "iPhone16,1",
            "x-app-version": "6.2.2",
            "x-os-version": "18.0"
        }
        
        # State tokens
        self.access_token: Optional[str] = None
        self.refresh_token: Optional[str] = None
        self.vin3s_token: Optional[str] = None
        self.vin3s_refresh_token: Optional[str] = None
        self.user_id: Optional[str] = None
        self.vg_id: Optional[str] = None
        self.villa_owner_id: Optional[str] = None
        self.clock_offset_sec: float = 0.0

    def sync_net_clock(self) -> float:
        """Đồng bộ thời gian chuẩn từ máy chủ NTP/WorldTime để canh mili-giây."""
        try:
            start_t = time.time()
            resp = self.session.get("https://worldtimeapi.org/api/timezone/Asia/Ho_Chi_Minh", timeout=5)
            if resp.status_code == 200:
                data = resp.json()
                server_unixtime = data.get("unixtime", 0) + (data.get("raw_offset", 0))
                # Tính độ lệch giữa đồng hồ máy tính và server
                self.clock_offset_sec = (time.time() - start_t) / 2
                logger.info(f"Đồng bộ giờ mạng thành công. Offset: {self.clock_offset_sec:.3f}s")
                return self.clock_offset_sec
        except Exception as e:
            logger.warning(f"Không thể đồng bộ giờ mạng: {e}. Sử dụng giờ máy cục bộ.")
        return 0.0

    def get_auth_headers(self) -> Dict[str, str]:
        """Tạo headers kèm theo các token xác thực."""
        headers = self.base_headers.copy()
        if self.access_token:
            clean_acc = self.access_token.strip()
            if clean_acc.lower().startswith("bearer "):
                clean_acc = clean_acc[7:].strip()
            headers["Authorization"] = f"Bearer {clean_acc}"
        if self.vin3s_token:
            clean_vin = self.vin3s_token.strip()
            if "bearer " in clean_vin.lower():
                clean_vin = clean_vin.split("bearer ")[-1].strip()
            headers["Vin3S-Authorization"] = f"https://vin3s.au.auth0.com/api/v2 bearer {clean_vin}"
        return headers

    def login(self, username: str, password: str) -> bool:
        """Đăng nhập lấy Token phiên làm việc."""
        payload = {
            "channel": "3",
            "username": username,
            "password": password
        }
        
        try:
            resp = self.session.post(
                self.BASE_IDENTITY_URL,
                headers=self.base_headers,
                json=payload,
                timeout=20
            )
            
            # Xử lý nếu bị WAF 403
            if resp.status_code == 403:
                alt_headers = self.base_headers.copy()
                alt_headers["User-Agent"] = "okhttp/4.9.3"
                resp = self.session.post(
                    self.BASE_IDENTITY_URL,
                    headers=alt_headers,
                    json=payload,
                    timeout=20
                )
                
            resp.raise_for_status()
            data = resp.json().get("data")
            if not data:
                raise ValueError("Không nhận được data từ phản hồi đăng nhập.")
                
            self.access_token = data.get("accessToken")
            self.refresh_token = data.get("refreshToken")
            self.vin3s_token = data.get("vin3sToken")
            self.vin3s_refresh_token = data.get("vin3sRefreshToken")
            self.user_id = data.get("userId") or data.get("userID")
            self.vg_id = data.get("vgId") or data.get("vgID")
            self.villa_owner_id = data.get("villaOwnerId") or data.get("ownerId")
            
            # Lưu cache token nếu có đường dẫn
            if self.token_cache_path:
                token_data = {
                    "access_token": self.access_token,
                    "refresh_token": self.refresh_token,
                    "vin3s_token": self.vin3s_token,
                    "vin3s_refresh_token": self.vin3s_refresh_token,
                    "user_id": self.user_id,
                    "vg_id": self.vg_id,
                    "villa_owner_id": self.villa_owner_id
                }
                with open(self.token_cache_path, "w", encoding="utf-8") as f:
                    json.dump(token_data, f, indent=2)
                    
            logger.info("Đăng nhập tài khoản Vinpearl thành công!")
            return True
        except Exception as e:
            logger.error(f"Đăng nhập thất bại: {e}")
            return False

    def fetch_villa_owner_id_2026(self) -> Optional[str]:
        """Lấy Villa Owner ID cho gói nghỉ dưỡng năm 2026."""
        url = f"{self.BASE_HMS_URL}/villa-owner"
        params = {"isIncludedNextYear": "true"}
        headers = self.get_auth_headers()
        
        try:
            resp = self.session.get(url, headers=headers, params=params, timeout=20)
            resp.raise_for_status()
            owners = resp.json().get("data", [])
            
            if not owners:
                logger.warning("Không tìm thấy danh sách Owner trong tài khoản.")
                return None
                
            # Logic: Chọn owner index giữa cho năm 2026
            target_idx = len(owners) // 2
            selected = owners[target_idx]
            self.villa_owner_id = selected.get("id") or selected.get("villaOwnerId")
            logger.info(f"Đã chọn Owner 2026 (Index {target_idx}/{len(owners)}): {self.villa_owner_id}")
            return self.villa_owner_id
        except Exception as e:
            logger.error(f"Lỗi khi lấy thông tin Villa Owner: {e}")
            return None

    def search_room_availability(
        self,
        property_code: str,
        property_id: str,
        arrival_date: str,
        departure_date: str,
        adults: int = 2,
        children: int = 0
    ) -> Dict[str, Any]:
        """Quét và tìm kiếm danh sách phòng trống."""
        url = f"{self.BASE_HMS_URL}/booking/get-multiple-room-availability-with-paging-new"
        headers = self.get_auth_headers()
        
        payload = {
            "pageIndex": 0,
            "pageSize": 1000,
            "propertyCode": property_code,
            "request": {
                "arrivalDate": arrival_date,
                "departureDate": departure_date,
                "benefitTypeString": "",
                "includePoint": True,
                "isSkPromotion": True,
                "propertyID": property_id,
                "requestorId": self.user_id,
                "villaOwnerId": self.villa_owner_id,
                "roomOccupancies": [
                    {
                        "roomIndex": 0,
                        "indexOf": 0,
                        "numberOfAdult": adults,
                        "numberOfChild": children,
                        "numberOfInfant": 0,
                        "totalOccupancy": adults + children,
                        "totalQuantity": 1
                    }
                ]
            }
        }
        
        resp = self.session.post(url, headers=headers, json=payload, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def build_booking_payload(
        self,
        property_code: str,
        property_id: str,
        arrival_date: str,
        departure_date: str,
        room_data: Dict[str, Any],
        booker_info: Dict[str, str],
        adults: int = 2,
        children: int = 0
    ) -> Dict[str, Any]:
        """Đóng gói dữ liệu đặt phòng theo chuẩn API CloudHMS."""
        arrival_iso = f"{arrival_date}T00:00:00Z"
        departure_iso = f"{departure_date}T00:00:00Z"
        
        rate_plan = room_data.get("ratePlan", {})
        
        reservation = {
            "profiles": [
                {
                    "profileType": "Booker",
                    "firstName": booker_info.get("firstName", "Minh"),
                    "lastName": booker_info.get("lastName", "Tran"),
                    "email": booker_info.get("email", ""),
                    "phoneNumber": booker_info.get("phone", ""),
                    "nationality": "VN",
                    "phoneCode": "84",
                    "gender": "other"
                },
                {
                    "profileType": "Guest",
                    "firstName": booker_info.get("firstName", "Minh"),
                    "lastName": booker_info.get("lastName", "Tran"),
                    "email": booker_info.get("email", ""),
                    "phoneNumber": booker_info.get("phone", ""),
                    "nationality": "VN",
                    "phoneCode": "84",
                    "gender": "other"
                }
            ],
            "roomRates": [
                {
                    "allotmentId": room_data.get("allotmentId", ""),
                    "ratePlanCode": rate_plan.get("ratePlanCode", ""),
                    "ratePlanRefID": rate_plan.get("ratePlanRefID", ""),
                    "roomTypeCode": room_data.get("roomTypeCode", ""),
                    "roomTypeName": room_data.get("roomTypeName", ""),
                    "roomTypeRefID": room_data.get("roomTypeRefID", ""),
                    "stayDate": arrival_iso
                }
            ],
            "roomOccupancy": {
                "numberOfAdult": adults,
                "numberOfChild": children,
                "numberOfInfant": 0
            },
            "specialRequests": [
                {
                    "requestType": "BookerInstruction",
                    "requestContent": "Dat phong qua he thong tu dong"
                }
            ],
            "benefitTypeString": "",
            "isPackagesSpecified": False,
            "isProfilesSpecified": True,
            "isRoomRatesSpecified": True,
            "isSpecialRequestSpecified": True
        }
        
        # Nếu có thông tin Villa Owner
        if self.villa_owner_id:
            reservation["villaInfo"] = {
                "userId": self.user_id,
                "villaOwnerId": self.villa_owner_id,
                "stayNight": 1,
                "point": 0,
                "userEmail": booker_info.get("email", "")
            }
            
        payload = {
            "propertyCode": property_code,
            "propertyId": property_id,
            "arrivalDate": arrival_iso,
            "departureDate": departure_iso,
            "distributionChannel": "VE_ANDROID",
            "benefitTypeString": "",
            "reservations": [reservation]
        }
        return payload

    def execute_booking(self, payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Gửi lệnh đặt phòng (Create Booking)."""
        url = f"{self.BASE_HMS_URL}/booking/create"
        headers = self.get_auth_headers()
        
        try:
            resp = self.session.post(url, headers=headers, json=payload, timeout=10)
            res_json = resp.json()
            is_success = res_json.get("isSuccess", False)
            return is_success, res_json
        except Exception as e:
            return False, {"error": str(e)}
