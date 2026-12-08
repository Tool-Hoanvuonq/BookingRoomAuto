import requests
import uuid
import logging
import json
import time
from typing import Dict, Any, Optional, List
from api.constants import (
    CREATE_BOOKING_URL, CREATE_PAYMENT_URL, VERIFY_AVAILABILITY_URL,
    CHECKOUT_BOOKING_URL, CHECKOUT_CART_URL, BRIDGE_SERVER_URL,
    MY_ORDERS_URL, MY_ORDERS_FALLBACK_URL,
)
from api.client import HttpClient
from api.captcha_service import CaptchaService
from models.hotel import RoomCandidate
from models.booking import BookerProfile, BookingResult

logger = logging.getLogger("BookingService")


class BookingService:
    """Xử lý đóng gói payload và gửi lệnh đặt phòng siêu tốc (Ultra Fast Booking) chuẩn CloudHMS API."""

    def __init__(self, http_client: HttpClient, captcha_service: Optional[CaptchaService] = None):
        self.http_client = http_client
        self.captcha_service = captcha_service or CaptchaService()

    def verify_point_availability(
        self,
        arrival_iso: str,
        villa_owner_id: str,
        user_email: str,
        point: int,
        stay_night: int = 1
    ) -> bool:
        """
        Gửi yêu cầu kiểm tra tính khả dụng của điểm chủ Villa (Step xác thực trước khi đặt).
        POST /mobile-vinpearl/villa-owner/verify-availability
        """
        def _clean_iso(date_val: str) -> str:
            if not date_val:
                return ""
            d_part = str(date_val).split("T")[0].strip()
            return f"{d_part}T07:00:00Z"

        verify_body = {
            "arrivalDate": _clean_iso(arrival_iso),
            "los": int(stay_night),
            "point": -abs(int(point)),
            "stayNight": -abs(int(stay_night)),
            "userEmail": user_email,
            "villaOwnerId": villa_owner_id
        }

        try:
            logger.info(f"[BookingService] Đang xác thực điểm Villa Owner: {verify_body}")
            resp = self.http_client.post(
                url=VERIFY_AVAILABILITY_URL,
                json=verify_body,
                timeout=10
            )
            res_json = resp.json() if resp else {}
            is_valid = bool(res_json.get("isSuccess", False) and res_json.get("data", False))
            logger.info(f"[BookingService] Kết quả xác thực điểm: {is_valid} (Response: {res_json})")
            return is_valid
        except Exception as e:
            logger.warning(f"[BookingService] Lỗi khi gọi verify-availability: {e}")
            return True # Không chặn nếu endpoint bị lỗi mạng tạm thời

    def build_payload(
        self,
        candidate: RoomCandidate,
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str] = None,
        villa_owner_id: Optional[str] = None,
        adults: int = 2,
        children: int = 0,
        rooms: int = 1,
        captcha_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Đóng gói toàn bộ payload đặt phòng chuẩn theo đặc tả CloudHMS API (chuẩn 100% Mobile Vinpearl).
        """
        def _clean_iso(date_val: str) -> str:
            if not date_val:
                return ""
            d_part = str(date_val).split("T")[0].strip()
            return f"{d_part}T00:00:00Z"

        arr_date_iso = _clean_iso(arrival_iso)
        dep_date_iso = _clean_iso(departure_iso)

        # Chuẩn hóa số điện thoại và thông tin booker / guest
        clean_booker_phone = (booker.phone or "").replace("+84", "").replace("+", "").strip() or "0908072486"
        if clean_booker_phone.startswith("0") and len(clean_booker_phone) == 10:
            clean_booker_phone = clean_booker_phone[1:]

        clean_guest_phone = (booker.guest_phone or booker.phone or "").replace("+84", "").replace("+", "").strip() or "09067967678"
        if clean_guest_phone.startswith("0") and len(clean_guest_phone) == 10:
            clean_guest_phone = clean_guest_phone[1:]

        booker_email = booker.email or "huynhsonghuong1604@gmail.com"
        booker_first = booker.first_name or "Tan Thinh"
        booker_last = booker.last_name or "Huynh"

        guest_email = booker.guest_email or booker_email
        guest_first = booker.guest_first_name or "s"
        guest_last = booker.guest_last_name or "t"

        booker_prof = {
            "dbId": "",
            "email": booker_email,
            "firstName": booker_first,
            "gender": "other",
            "identityID": "00000000-0000-0000-0000-000000000000",
            "lastName": booker_last,
            "nationality": "VN",
            "phoneNumber": f"+84{clean_booker_phone}",
            "profileRefID": "00000000-0000-0000-0000-000000000000",
            "profileType": "Booker",
            "referenceIds": [
                {"name": "phone", "value": clean_booker_phone},
                {"name": "phoneCode", "value": "84"}
            ]
        }

        guest_prof = {
            "dbId": "",
            "email": guest_email,
            "firstName": guest_first,
            "gender": "other",
            "identityID": "00000000-0000-0000-0000-000000000000",
            "lastName": guest_last,
            "nationality": "VN",
            "phoneNumber": f"+84{clean_guest_phone}",
            "profileRefID": "00000000-0000-0000-0000-000000000000",
            "profileType": "Guest",
            "referenceIds": [
                {"name": "phone", "value": clean_guest_phone},
                {"name": "phoneCode", "value": "84"}
            ]
        }

        # Tạo danh sách roomRates cho tất cả các đêm lưu trú
        room_rates: List[Dict[str, Any]] = []
        stay_dates = candidate.stay_dates if candidate.stay_dates else [arr_date_iso]
        for sd in stay_dates:
            sd_norm = _clean_iso(sd)
            room_rates.append({
                "allotmentId": candidate.allotment_id or "",
                "ratePlanCode": candidate.rate_plan_code or "",
                "ratePlanRefID": candidate.rate_plan_ref_id or "",
                "roomTypeCode": candidate.room_type_code or "",
                "roomTypeName": candidate.room_type_name or "",
                "roomTypeRefID": candidate.room_type_ref_id or "",
                "stayDate": sd_norm
            })

        stay_nights = max(1, len(stay_dates))

        # Xây dựng danh sách reservations (1 reservation trên 1 phòng)
        reservations_list: List[Dict[str, Any]] = []
        for _ in range(max(1, rooms)):
            res_item: Dict[str, Any] = {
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
                        "requestContent": " ",
                        "requestType": "BookerInstruction"
                    }
                ]
            }

            if candidate.total_amount and candidate.total_amount > 0:
                res_item["totalAmount"] = {
                    "amount": float(candidate.total_amount),
                    "currencyCode": "VND"
                }

            reservations_list.append(res_item)

        # Top-level payload
        payload: Dict[str, Any] = {
            "arrivalDate": arr_date_iso,
            "departureDate": dep_date_iso,
            "benefitTypeString": "None",
            "distributionChannel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
            "propertyCode": candidate.property_code,
            "propertyId": candidate.property_id,
            "reservations": reservations_list,
            "specialRequests": []
        }

        if captcha_token:
            payload["CaptchaToken"] = captcha_token

        # Thông tin Villa Owner (Nằm ở Top-Level của payload theo đúng kiến trúc CloudHMS)
        requires_villa = bool(
            (candidate.points_required and candidate.points_required > 0) or
            (candidate.rate_plan_code and candidate.rate_plan_code.upper().startswith("VCB")) or
            villa_owner_id
        )

        if requires_villa and villa_owner_id:
            from core.settings_manager import SettingsManager
            saved_cfg = SettingsManager.load_settings() or {}
            pts_per_night = int(saved_cfg.get("points_per_room_night", 20))
            calc_points = int(candidate.points_required or 0)
            if calc_points <= 0:
                calc_points = max(1, int(rooms)) * max(1, int(stay_nights)) * pts_per_night
            payload["villaInfo"] = {
                "point": calc_points,
                "stayNight": int(stay_nights),
                "userEmail": booker_email,
                "userId": user_id or "",
                "villaOwnerId": villa_owner_id
            }

        # Sinh chữ ký số RSA 2048-bit chuẩn Vinpearl (SignatureBtb)
        try:
            from api.signature_service import signature_service
            total_vnd = float(candidate.total_amount or 0.0)
            data_to_sign = f"{candidate.property_id}_{arr_date_iso}_{dep_date_iso}_{user_id or ''}_{int(total_vnd)}"
            payload["signature"] = signature_service.build_signature_btb(data_to_sign)
            logger.info(f"[BookingService] Đã đính kèm SignatureBtb RSA chính chủ vào payload! (Keysign: {payload['signature']['keysign'][:30]}...)")
        except Exception as e:
            logger.warning(f"[BookingService] Không thể tạo chữ ký RSA: {e}")

        return payload

    def get_integrity_token_from_redfinger(self, request_hash: str = "") -> Optional[str]:
        """
        Gọi sang Redfinger (thông qua Bridge Server) để lấy X-Integrity-Token do Google Play Services cấp.
        Hoàn toàn qua API, không click tọa độ màn hình.
        """
        try:
            url = f"{BRIDGE_SERVER_URL}/get_integrity_token"
            logger.info(f"[BookingService] Đang gọi Redfinger lấy X-Integrity-Token (hash={request_hash[:16]}...)...")
            print(f"[REDFINGER BRIDGE] Đang yêu cầu Redfinger cấp Google Play Integrity Token...")
            resp = requests.post(url, json={"hash": request_hash}, timeout=12)
            if resp.status_code == 200:
                data = resp.json()
                token = data.get("token")
                if token:
                    logger.info(f"[BookingService] -> Đã nhận X-Integrity-Token từ Redfinger thành công!")
                    print(f"[REDFINGER BRIDGE] -> ĐÃ NHẬN TOKEN THÀNH CÔNG TỪ REDFINGER! ({token[:35]}...)")
                    return str(token)
            logger.warning(f"[BookingService] Bridge Server phản hồi: {resp.text}")
        except Exception as e:
            logger.warning(f"[BookingService] Không thể kết nối tới Bridge Server / Redfinger: {e}")
            print(f"[REDFINGER BRIDGE] Lưu ý: Chưa kết nối được tới Redfinger Bridge: {e}")
        return None

    def execute_booking(self, payload: Dict[str, Any], captcha_token: Optional[str] = None) -> BookingResult:
        """
        Gửi yêu cầu POST tạo đơn đặt phòng trực tiếp đến hệ thống CloudHMS với Token từ Redfinger.
        """
        import hashlib
        prop_id = str(payload.get("propertyId", ""))
        arr_date = str(payload.get("arrivalDate", ""))
        hash_src = f"{prop_id}_{arr_date}_{str(uuid.uuid4())}"
        request_hash = hashlib.sha256(hash_src.encode("utf-8")).hexdigest()

        # 1. Gọi Redfinger để lấy X-Integrity-Token (API thuần, không click tọa độ)
        integrity_token = self.get_integrity_token_from_redfinger(request_hash)

        headers = self.http_client.get_auth_headers()
        headers["X-Request-Id"] = str(uuid.uuid4())

        # Gắn chữ ký RSA SignatureBtb vào Header
        sig_data = payload.get("signature")
        if sig_data:
            headers["SignatureBtb"] = json.dumps(sig_data)

        # 2. Xử lý Token: Nếu có Integrity Token thì BỎ QUA Captcha (server không đòi hỏi captcha nữa)
        if integrity_token:
            headers["X-Integrity-Token"] = integrity_token
            payload.pop("CaptchaToken", None)
            token = None
            print(f"[BookingService] -> Đã gắn X-Integrity-Token từ Redfinger. Bỏ qua giải Captcha!")
        else:
            token = captcha_token or payload.get("CaptchaToken")
            if not token:
                token = self.captcha_service.get_token()
            if token:
                payload["CaptchaToken"] = token
                headers["X-Recaptcha-Token"] = token

        # In log chi tiết ra Console / Terminal
        print(f"\n{'='*20} [SENDING BOOKING REQUEST] {'='*20}")
        print(f"URL: {CREATE_BOOKING_URL}")
        print(f"Headers Auth: {headers.get('Authorization', '')[:32]}... | Vin3s: {headers.get('Vin3S-Authorization', '')[:20]}...")
        if integrity_token:
            print(f"X-Integrity-Token: {integrity_token[:35]}...")
        elif token:
            print(f"Attached Captcha: {token[:30]}...")
        print(f"Payload JSON:\n{json.dumps(payload, indent=2, ensure_ascii=False)}")
        print(f"{'='*60}\n")

        try:
            resp = self.http_client.post(
                url=CREATE_BOOKING_URL,
                json=payload,
                headers=headers,
                timeout=12
            )

            try:
                res_json = resp.json()
            except Exception:
                res_json = {}

            is_success = bool(res_json.get("isSuccess", False)) or (resp.status_code == 200 and not res_json.get("errors") and bool(res_json.get("data")))
            status_code = str(res_json.get("code") or resp.status_code)
            message = str(res_json.get("message") or "")

            data = res_json.get("data", {})
            reservation_no = None
            if isinstance(data, dict):
                reservation_no = data.get("itineraryNumber") or data.get("reservationNumber") or data.get("bookingCode") or data.get("code")

            if not is_success and not message:
                message = self._extract_error_detail(res_json, resp.text)

            # Nếu gặp lỗi 1012 và chưa có token (hoặc token cũ), tự động thử lại 1 lần bằng cách lấy token tươi từ Redfinger
            if not is_success and (status_code == "1012" or "1012" in str(message) or "Android version not support" in str(message)):
                print("\n[+] PHÁT HIỆN LỖI 1012: Đang tự động thử lấy Fresh Token từ Redfinger và gửi lại API...")
                fresh_token = self.get_integrity_token_from_redfinger(request_hash)
                if fresh_token:
                    headers["X-Integrity-Token"] = fresh_token
                    payload.pop("CaptchaToken", None)
                    retry_resp = self.http_client.post(url=CREATE_BOOKING_URL, json=payload, headers=headers, timeout=12)
                    try:
                        retry_json = retry_resp.json()
                    except Exception:
                        retry_json = {}
                    if bool(retry_json.get("isSuccess", False)) or (retry_resp.status_code == 200 and not retry_json.get("errors")):
                        is_success = True
                        res_json = retry_json
                        status_code = "200"
                        data = retry_json.get("data", {})
                        if isinstance(data, dict):
                            reservation_no = data.get("itineraryNumber") or data.get("reservationNumber")
                        message = f"Đặt phòng thành công với Fresh Token Redfinger! Mã: {reservation_no}"
                        print(f"[RETRY SUCCESS] {message}")

            # In kết quả phản hồi ra Console
            if is_success:
                print(f"[BOOKING SUCCESS] HTTP {resp.status_code} | ReservationNo: {reservation_no}")
                print(f"[RESPONSE JSON] {json.dumps(res_json, indent=2, ensure_ascii=False)}\n")

                # Bước 2: Thanh toán bằng điểm Villa Owner nếu cần
                villa_info = payload.get("villaInfo")
                if villa_info and reservation_no:
                    pay_body = {
                        "itineraryNumber": str(reservation_no),
                        "paymentGateway": "villaPoint",
                        "point": int(villa_info.get("point", 0)),
                        "stayNight": int(villa_info.get("stayNight", 1)),
                        "userEmail": str(villa_info.get("userEmail", "")),
                        "userId": str(villa_info.get("userId", "")),
                        "villaOwnerId": str(villa_info.get("villaOwnerId", ""))
                    }
                    if token:
                        pay_body["CaptchaToken"] = token

                    print(f"[SENDING PAYMENT CONFIRMATION] {CREATE_PAYMENT_URL}")
                    print(f"Pay Payload: {json.dumps(pay_body, indent=2, ensure_ascii=False)}")
                    try:
                        pay_resp = self.http_client.post(url=CREATE_PAYMENT_URL, json=pay_body, headers=headers, timeout=12)
                        pay_json = pay_resp.json() if pay_resp else {}
                        pay_status = str(pay_json.get("status", "")).upper()
                        pay_ok = bool(pay_json.get("isSuccess", False)) or pay_status in ["BOOKED", "CONFIRMED", "SUCCESS"]
                        if pay_ok:
                            print(f"[PAYMENT CONFIRMED] Point deduction successful!")
                            message = "Đặt phòng & Trừ điểm thành công (CONFIRMED)"
                        else:
                            pay_err = self._extract_error_detail(pay_json, pay_resp.text if pay_resp else "")
                            print(f"[PAYMENT WARN] {pay_err}")
                            message = f"Tạo đơn thành công ({reservation_no}), thanh toán: {pay_err}"
                    except Exception as pe:
                        logger.warning(f"Lỗi thanh toán điểm: {pe}")
            else:
                print(f"[BOOKING FAILED] HTTP {resp.status_code} | Code: {status_code} | Message: {message}")
                print(f"[RAW SERVER RESPONSE] {resp.text}\n")

            return BookingResult(
                is_success=is_success,
                status_code=status_code,
                message=message,
                reservation_number=reservation_no,
                raw_response=res_json if res_json else {"raw_text": resp.text}
            )

        except Exception as e:
            logger.error(f"[BookingService] Ngoại lệ khi đặt phòng: {e}")
            print(f"[BOOKING EXCEPTION] {e}\n")
            return BookingResult(
                is_success=False,
                status_code="EXCEPTION",
                message=str(e),
                reservation_number=None,
                raw_response={"error": str(e)}
            )

    def _extract_error_detail(self, res_json: Any, resp_text: str = "") -> str:
        """Trích xuất chi tiết lỗi chuẩn xác từ phản hồi của server."""
        if isinstance(res_json, dict):
            if res_json.get("message"):
                return str(res_json["message"])
            if "errors" in res_json and isinstance(res_json["errors"], list) and res_json["errors"]:
                err0 = res_json["errors"][0]
                if isinstance(err0, dict):
                    return str(err0.get("message") or err0.get("code") or err0)
                return str(err0)
            if res_json.get("error"):
                return str(res_json["error"])
            if res_json.get("description"):
                return str(res_json["description"])
            if res_json.get("title"):
                return str(res_json["title"])
        if resp_text:
            return resp_text[:180]
        return "Lỗi từ chối từ máy chủ CloudHMS (HTTP 400)"

    def fetch_my_booked_rooms(
        self,
        page_index: int = 1,
        page_size: int = 30,
        account_label: str = "",
    ) -> tuple:
        """
        Gọi API MyVinpearl (vpt/order/my-orders-with-details) để lấy danh sách phòng đã đặt.
        Trả về: (ok: bool, rows: List[Dict[str, Any]], message: str)
        """
        if not self.http_client.is_authenticated():
            return False, [], "Chưa có phiên đăng nhập (access_token) cho tài khoản này."

        params = {"pageIndex": page_index, "pageSize": page_size}
        last_err = ""
        raw_items: List[Dict[str, Any]] = []

        for endpoint in (MY_ORDERS_URL, MY_ORDERS_FALLBACK_URL):
            try:
                resp = self.http_client.get(endpoint, params=params, timeout=12)
                if resp.status_code == 401:
                    return False, [], "Token hết hạn (HTTP 401) — hãy đăng nhập lại tài khoản."
                if resp.status_code == 200:
                    body = resp.json()
                    data = body.get("data") if isinstance(body, dict) else body
                    if isinstance(data, dict):
                        for k in ("items", "orders", "bookings", "reservations", "result", "list"):
                            if isinstance(data.get(k), list):
                                raw_items = data[k]
                                break
                    elif isinstance(data, list):
                        raw_items = data
                    break
                last_err = f"HTTP {resp.status_code}: {resp.text[:160]}"
            except Exception as e:
                last_err = str(e)

        if not raw_items and last_err:
            return False, [], f"Không lấy được danh sách phòng từ API ({last_err})"

        normalized: List[Dict[str, Any]] = []
        for item in raw_items:
            if not isinstance(item, dict):
                continue
            res0 = {}
            for rk in ("reservations", "bookingDetails", "items", "rooms"):
                sub = item.get(rk)
                if isinstance(sub, list) and sub and isinstance(sub[0], dict):
                    res0 = sub[0]
                    break

            code = (
                item.get("itineraryNumber")
                or item.get("reservationNumber")
                or item.get("bookingCode")
                or item.get("orderCode")
                or item.get("orderId")
                or res0.get("reservationNumber")
                or res0.get("confirmationNumber")
                or "—"
            )
            prop = item.get("property") if isinstance(item.get("property"), dict) else {}
            hotel = (
                item.get("propertyName")
                or item.get("hotelName")
                or prop.get("name")
                or res0.get("propertyName")
                or res0.get("hotelName")
                or "—"
            )
            room = (
                res0.get("roomTypeName")
                or res0.get("roomName")
                or item.get("roomTypeName")
                or item.get("roomName")
                or item.get("productName")
                or "—"
            )
            ci = str(
                res0.get("arrivalDate")
                or res0.get("checkInDate")
                or item.get("arrivalDate")
                or item.get("checkInDate")
                or item.get("checkinDate")
                or ""
            )[:10]
            co = str(
                res0.get("departureDate")
                or res0.get("checkOutDate")
                or item.get("departureDate")
                or item.get("checkOutDate")
                or item.get("checkoutDate")
                or ""
            )[:10]
            dates = f"{ci} → {co}" if (ci or co) else "—"

            guest = (
                item.get("guestName")
                or item.get("bookerName")
                or res0.get("guestName")
                or f"{item.get('firstName', '')} {item.get('lastName', '')}".strip()
                or "—"
            )
            pts = item.get("point") or item.get("usedPoint") or item.get("totalPoint") or res0.get("point")
            total_amt = item.get("totalAmount") or item.get("finalAmount") or item.get("amount")
            if pts:
                price_str = f"{pts} điểm"
            elif total_amt:
                try:
                    price_str = f"{int(float(total_amt)):,} đ"
                except Exception:
                    price_str = str(total_amt)
            else:
                price_str = "—"

            status = str(
                item.get("status")
                or item.get("bookingStatus")
                or item.get("orderStatus")
                or item.get("paymentStatus")
                or res0.get("status")
                or "CONFIRMED"
            )
            created = str(
                item.get("createdDate")
                or item.get("bookingDate")
                or item.get("createdAt")
                or ""
            )[:19].replace("T", " ")

            normalized.append({
                "booking_code": str(code),
                "hotel_name": str(hotel),
                "room_name": str(room),
                "dates": dates,
                "guest_name": str(guest),
                "price": price_str,
                "status": status,
                "account": account_label or "—",
                "created_at": created or "—",
            })

        return True, normalized, f"Đã tải {len(normalized)} đơn đặt phòng từ MyVinpearl API."
