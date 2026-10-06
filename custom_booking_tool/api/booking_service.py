import uuid
import logging
from typing import Dict, Any, Optional
from api.constants import CREATE_BOOKING_URL
from api.client import HttpClient
from models.hotel import RoomCandidate
from models.booking import BookerProfile, BookingResult

logger = logging.getLogger("BookingService")


class BookingService:
    """Xử lý đóng gói payload và gửi lệnh đặt phòng siêu tốc (Ultra Fast Booking)."""

    def __init__(self, http_client: HttpClient):
        self.http_client = http_client

    def build_payload(
        self,
        candidate: RoomCandidate,
        booker: BookerProfile,
        arrival_iso: str,
        departure_iso: str,
        user_id: Optional[str] = None,
        villa_owner_id: Optional[str] = None,
        adults: int = 1,
        children: int = 0
    ) -> Dict[str, Any]:
        """
        Đóng gói toàn bộ payload đặt phòng chuẩn theo đặc tả CloudHMS API.
        """
        # Chuẩn hóa ISO ngày
        if "T" not in arrival_iso:
            arr_date_iso = f"{arrival_iso}T00:00:00Z"
        else:
            arr_date_iso = arrival_iso

        if "T" not in departure_iso:
            dep_date_iso = f"{departure_iso}T00:00:00Z"
        else:
            dep_date_iso = departure_iso

        stay_date = candidate.stay_dates[0] if candidate.stay_dates else arr_date_iso

        reservation: Dict[str, Any] = {
            "profiles": [
                {
                    "profileType": "Booker",
                    "firstName": booker.first_name,
                    "lastName": booker.last_name,
                    "email": booker.email,
                    "phoneNumber": booker.phone,
                    "nationality": booker.nationality,
                    "phoneCode": "84",
                    "gender": booker.gender
                },
                {
                    "profileType": "Guest",
                    "firstName": booker.first_name,
                    "lastName": booker.last_name,
                    "email": booker.email,
                    "phoneNumber": booker.phone,
                    "nationality": booker.nationality,
                    "phoneCode": "84",
                    "gender": booker.gender
                }
            ],
            "roomRates": [
                {
                    "allotmentId": candidate.allotment_id,
                    "ratePlanCode": candidate.rate_plan_code,
                    "ratePlanRefID": candidate.rate_plan_ref_id,
                    "roomTypeCode": candidate.room_type_code,
                    "roomTypeName": candidate.room_type_name,
                    "roomTypeRefID": candidate.room_type_ref_id,
                    "stayDate": stay_date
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
        if villa_owner_id:
            reservation["villaInfo"] = {
                "userId": user_id or "",
                "villaOwnerId": villa_owner_id,
                "stayNight": 1,
                "point": candidate.points_required,
                "userEmail": booker.email
            }

        payload: Dict[str, Any] = {
            "propertyCode": candidate.property_code,
            "propertyId": candidate.property_id,
            "arrivalDate": arr_date_iso,
            "departureDate": dep_date_iso,
            "distributionChannel": "VE_ANDROID",
            "benefitTypeString": "",
            "reservations": [reservation]
        }

        return payload

    def execute_booking(self, payload: Dict[str, Any]) -> BookingResult:
        """
        Gửi yêu cầu POST tạo đơn đặt phòng trực tiếp đến hệ thống CloudHMS.
        """
        headers = self.http_client.get_auth_headers()
        headers["X-Request-Id"] = str(uuid.uuid4())

        try:
            resp = self.http_client.post(
                url=CREATE_BOOKING_URL,
                json=payload,
                headers=headers,
                timeout=10
            )

            res_json = resp.json()
            is_success = bool(res_json.get("isSuccess", False))
            status_code = str(res_json.get("code") or resp.status_code)
            message = str(res_json.get("message") or "")

            data = res_json.get("data", {})
            reservation_no = None
            if isinstance(data, dict):
                reservation_no = data.get("reservationNumber") or data.get("bookingCode")

            if not is_success and not message:
                message = self._extract_error_detail(res_json)

            return BookingResult(
                is_success=is_success,
                status_code=status_code,
                message=message,
                reservation_number=reservation_no,
                raw_response=res_json
            )

        except Exception as e:
            logger.error(f"[BookingService] Ngoại lệ khi đặt phòng: {e}")
            return BookingResult(
                is_success=False,
                status_code="EXCEPTION",
                message=str(e),
                reservation_number=None,
                raw_response={"error": str(e)}
            )

    def _extract_error_detail(self, res_json: Dict[str, Any]) -> str:
        """Trích xuất chi tiết lỗi từ phản hồi của server."""
        if "errors" in res_json and isinstance(res_json["errors"], list) and res_json["errors"]:
            return str(res_json["errors"][0])
        if "error" in res_json:
            return str(res_json["error"])
        return "Lỗi không xác định khi tạo đơn đặt phòng"
