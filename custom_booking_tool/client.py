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
        
        # Default Headers chuẩn Mobile Vinpearl v6.2.2
        self.base_headers = {
            "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
            "X-App-Platform": "android",
            "X-Device-Model": "Samsung Galaxy S22",
            "Accept-Language": "vi-VN,vi;q=0.9",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "Accept-Encoding": "gzip, deflate, br"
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
        children: int = 0,
        rooms: int = 1,
        captcha_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """Đóng gói dữ liệu đặt phòng theo chuẩn API CloudHMS (kèm chữ ký RSA và Top-level villaInfo)."""
        import uuid
        try:
            from api.signature_service import signature_service
        except Exception:
            signature_service = None

        try:
            from api.captcha_service import CaptchaService
        except Exception:
            CaptchaService = None

        def _clean_iso(d: str) -> str:
            clean = str(d).split("T")[0].strip()
            return f"{clean}T00:00:00Z"

        arrival_iso = _clean_iso(arrival_date)
        departure_iso = _clean_iso(departure_date)

        rate_plan = room_data.get("ratePlan", {})
        total_vnd = float(room_data.get("total_amount") or rate_plan.get("totalAmount") or 0.0)

        # Chuẩn hóa số điện thoại
        raw_phone = booker_info.get("phone", "") or "0908072486"
        clean_phone = raw_phone.replace("+84", "").replace("+", "").strip()
        if clean_phone.startswith("0") and len(clean_phone) == 10:
            clean_phone = clean_phone[1:]

        booker_first = booker_info.get("firstName") or "Tan Thinh"
        booker_last = booker_info.get("lastName") or "Huynh"
        booker_email = booker_info.get("email") or "huynhsonghuong1604@gmail.com"

        booker_prof = {
            "dbId": "",
            "email": booker_email,
            "firstName": booker_first,
            "gender": "other",
            "identityID": "00000000-0000-0000-0000-000000000000",
            "lastName": booker_last,
            "nationality": "VN",
            "phoneNumber": f"+84{clean_phone}",
            "profileRefID": "00000000-0000-0000-0000-000000000000",
            "profileType": "Booker",
            "referenceIds": [
                {"name": "phone", "value": clean_phone},
                {"name": "phoneCode", "value": "84"}
            ]
        }

        guest_prof = {
            "dbId": "",
            "email": booker_email,
            "firstName": booker_first,
            "gender": "other",
            "identityID": "00000000-0000-0000-0000-000000000000",
            "lastName": booker_last,
            "nationality": "VN",
            "phoneNumber": f"+84{clean_phone}",
            "profileRefID": "00000000-0000-0000-0000-000000000000",
            "profileType": "Guest",
            "referenceIds": [
                {"name": "phone", "value": clean_phone},
                {"name": "phoneCode", "value": "84"}
            ]
        }

        stay_dates = room_data.get("stay_dates") or [arrival_iso]
        room_rates = []
        for sd in stay_dates:
            room_rates.append({
                "allotmentId": room_data.get("allotmentId") or "",
                "ratePlanCode": rate_plan.get("ratePlanCode") or "",
                "ratePlanRefID": rate_plan.get("ratePlanRefID") or "",
                "roomTypeCode": room_data.get("roomTypeCode") or "",
                "roomTypeName": room_data.get("roomTypeName") or "",
                "roomTypeRefID": room_data.get("roomTypeRefID") or "",
                "stayDate": _clean_iso(sd)
            })

        reservations_list = []
        for _ in range(max(1, rooms)):
            res_item = {
                "benefitTypeString": "None",
                "isPackagesSpecified": False,
                "isProfilesSpecified": True,
                "isRoomRatesSpecified": True,
                "isSpecialRequestSpecified": True,
                "profiles": [booker_prof, guest_prof],
                "roomOccupancy": {
                    "numberOfAdult": int(adults),
                    "numberOfChild": int(children),
                    "numberOfInfant": 0
                },
                "roomRates": room_rates,
                "specialRequests": [
                    {
                        "requestType": "BookerInstruction",
                        "requestContent": "Dat phong qua he thong tu dong"
                    }
                ]
            }
            if total_vnd > 0:
                res_item["totalAmount"] = {
                    "amount": total_vnd,
                    "currencyCode": "VND"
                }
            reservations_list.append(res_item)

        payload: Dict[str, Any] = {
            "propertyCode": property_code,
            "propertyId": property_id,
            "arrivalDate": arrival_iso,
            "departureDate": departure_iso,
            "distributionChannel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
            "benefitTypeString": "None",
            "reservations": reservations_list,
            "specialRequests": []
        }

        # Đính kèm Captcha nếu có
        token = captcha_token
        if not token and CaptchaService:
            try:
                token = CaptchaService().get_token()
            except Exception:
                pass
        if token:
            payload["CaptchaToken"] = token

        # Đính kèm thông tin Villa Owner ở TOP LEVEL (chuẩn CloudHMS)
        rp_code = str(rate_plan.get("ratePlanCode", "")).upper()
        points_req = int(room_data.get("points_required") or 0)
        is_villa = bool(self.villa_owner_id or points_req > 0 or rp_code.startswith("VCB"))
        if is_villa and self.villa_owner_id:
            payload["villaInfo"] = {
                "point": points_req,
                "stayNight": max(1, len(stay_dates)),
                "userEmail": booker_email,
                "userId": self.user_id or "",
                "villaOwnerId": self.villa_owner_id
            }

        # Sinh chữ ký số RSA 2048-bit chuẩn Vinpearl
        if signature_service:
            try:
                data_to_sign = f"{property_id}_{arrival_iso}_{departure_iso}_{self.user_id or ''}_{int(total_vnd)}"
                payload["signature"] = signature_service.build_signature_btb(data_to_sign)
                logger.info(f"Đã đính kèm SignatureBtb RSA vào payload đặt phòng.")
            except Exception as e:
                logger.warning(f"Không thể sinh chữ ký RSA: {e}")

        return payload

    def execute_booking(self, payload: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Gửi lệnh đặt phòng (Create Booking) kèm fallback Ký Duyệt Redfinger và Thanh toán điểm."""
        import uuid
        url = f"{self.BASE_HMS_URL}/booking/create"
        headers = self.get_auth_headers()
        headers["X-Request-Id"] = str(uuid.uuid4())

        print(f"\n{'='*20} [SENDING BOOKING REQUEST] {'='*20}")
        print(f"URL: {url}")
        print(f"Hotel: {payload.get('propertyCode')} | Dates: {payload.get('arrivalDate')} -> {payload.get('departureDate')}")
        if payload.get("villaInfo"):
            v_inf = payload["villaInfo"]
            print(f"VillaInfo: Owner={v_inf.get('villaOwnerId')[:12]}... | Point={v_inf.get('point')}")
        print(f"{'='*60}\n")

        try:
            resp = self.session.post(url, headers=headers, json=payload, timeout=12)
            try:
                res_json = resp.json()
            except Exception:
                res_json = {"raw_text": resp.text}

            is_success = bool(res_json.get("isSuccess", False)) or (resp.status_code == 200 and not res_json.get("errors") and bool(res_json.get("data")))
            status_code = str(res_json.get("code") or resp.status_code)
            message = str(res_json.get("message") or "")
            errors = res_json.get("errors") or []
            if errors and isinstance(errors, list):
                err0 = errors[0]
                if isinstance(err0, dict):
                    status_code = str(err0.get("code") or status_code)
                    message = str(err0.get("message") or message)

            data = res_json.get("data", {})
            reservation_no = None
            if isinstance(data, dict):
                reservation_no = data.get("itineraryNumber") or data.get("reservationNumber") or data.get("bookingCode") or data.get("code")

            print(f"[*] Response: HTTP {resp.status_code} | Code: {status_code} | Msg: {message}")

            # Fallback: Kích hoạt Ký Duyệt qua Termux/Redfinger nếu gặp lỗi 1012 (Google Play Integrity chặn)
            if not is_success and (status_code == "1012" or "1012" in str(message) or "Android version not support" in str(message)):
                logger.info("[!] PHAT HIEN CHOT CHAN BAO MAT 1012 (Yeu cau Google Play Integrity API)!")
                logger.info("[+] Dang kich hoat chuyen tiep tin hieu Ky Duyet sang Termux (Redfinger)...")
                try:
                    bridge_r = requests.get("http://127.0.0.1:8765/trigger_sign?x=360&y=1200", timeout=5)
                    if bridge_r.status_code == 200:
                        logger.info("[+] -> Da gui lenh ky sang Redfinger. Dang cho xac nhan giao dich...")
                        time.sleep(2.5)
                        chk_url = f"{self.BASE_HMS_URL}/vpt/order/my-orders-with-details"
                        chk_resp = self.session.get(chk_url, headers=headers, timeout=8)
                        if chk_resp and chk_resp.status_code == 200:
                            orders = chk_resp.json().get("data", [])
                            if orders:
                                latest_order = orders[0]
                                reservation_no = latest_order.get("itineraryNumber") or latest_order.get("orderId")
                                is_success = True
                                res_json["reservationNumber"] = reservation_no
                                res_json["data"] = latest_order
                                logger.info(f"[+] Ky duyet qua Redfinger thanh cong! Ma don: {reservation_no}")
                except Exception as b_err:
                    logger.warning(f"[-] Khong the ket noi toi Bridge Server: {b_err}")

            # Bước 2: Thanh toán bằng điểm Villa Owner nếu đặt phòng thành công
            if is_success and reservation_no and payload.get("villaInfo"):
                villa_info = payload["villaInfo"]
                pay_url = f"{self.BASE_HMS_URL}/villa-owner/create-payment"
                pay_body = {
                    "itineraryNumber": str(reservation_no),
                    "paymentGateway": "villaPoint",
                    "point": int(villa_info.get("point", 0)),
                    "stayNight": int(villa_info.get("stayNight", 1)),
                    "userEmail": str(villa_info.get("userEmail", "")),
                    "userId": str(villa_info.get("userId", "")),
                    "villaOwnerId": str(villa_info.get("villaOwnerId", ""))
                }
                if payload.get("CaptchaToken"):
                    pay_body["CaptchaToken"] = payload["CaptchaToken"]

                print(f"[*] Đang gửi yêu cầu thanh toán điểm Villa Owner...")
                try:
                    pay_resp = self.session.post(pay_url, json=pay_body, headers=headers, timeout=12)
                    pay_json = pay_resp.json() if pay_resp else {}
                    pay_status = str(pay_json.get("status", "")).upper()
                    if bool(pay_json.get("isSuccess", False)) or pay_status in ["BOOKED", "CONFIRMED", "SUCCESS"]:
                        print(f"[+] Thanh toán điểm thành công (CONFIRMED) cho đơn: {reservation_no}")
                        res_json["paymentStatus"] = "CONFIRMED"
                    else:
                        print(f"[-] Cảnh báo thanh toán điểm: {pay_json.get('message') or pay_json}")
                except Exception as pe:
                    logger.warning(f"Lỗi thanh toán điểm: {pe}")

            if reservation_no and "data" in res_json and isinstance(res_json["data"], dict):
                res_json["data"]["reservationNumber"] = reservation_no

            return is_success, res_json
        except Exception as e:
            logger.error(f"Lỗi ngoại lệ khi gửi lệnh đặt phòng: {e}")
            return False, {"error": str(e)}
