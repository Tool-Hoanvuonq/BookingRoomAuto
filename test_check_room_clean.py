import sys
import os
import io
import json

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, os.path.abspath("custom_booking_tool"))

# pyrefly: ignore [missing-import]
from api.client import HttpClient
# pyrefly: ignore [missing-import]
from api.auth_service import AuthService
# pyrefly: ignore [missing-import]
from api.constants import SEARCH_ROOM_URL_NEW

def test_check_room():
    client = HttpClient()
    auth = AuthService(client)
    success, msg, tokens = auth.login("s01nguyenth1968@gmail.com", "Vin2026@")
    print(f"Login: {success} | {msg}")

    payload = {
        "pageIndex": 0,
        "pageSize": 100,
        "propertyCode": "VPHLCR", # or VPLHLR
        "request": {
            "arrivalDate": "2026-12-09T07:00:00Z",
            "departureDate": "2026-12-10T07:00:00Z",
            "benefitTypeString": "point",
            "includePoint": True,
            "isSkPromotion": True,
            "propertyID": "9f474bc1-62f4-666b-1c63-7e7330412cfd",
            "requestorId": "",
            "roomOccupancies": [
                {
                    "indexOf": 2,
                    "numberOfAdult": 1,
                    "numberOfChild": 0,
                    "numberOfInfant": 0,
                    "roomIndex": 1,
                    "totalOccupancy": 0,
                    "totalQuantity": 0
                }
            ],
            "villaOwnerId": "2edde450-63f0-4805-be5b-d4104e6e720f"
        }
    }

    print("\n--- Sending Check Room Request ---")
    resp = client.post(SEARCH_ROOM_URL_NEW, json=payload)
    print(f"HTTP Status: {resp.status_code}")
    try:
        res_json = resp.json()
        print("Response isSuccess:", res_json.get("isSuccess"))
        print("Response httpStatus:", res_json.get("httpStatus"))
        print("Response errors:", res_json.get("errors"))
        data = res_json.get("data", {})
        mrr = data.get("multipleRoomRates", [])
        print(f"Found multipleRoomRates: {len(mrr)}")
        for idx, room in enumerate(mrr):
            for rar in room.get("roomAvailabilityRates", []):
                rp = rar.get("ratePlan", {})
                rt = rar.get("roomType", {})
                allotments = rar.get("allotments", [])
                qty = allotments[0].get("quantity") if allotments else 0
                print(f"  [Room #{idx+1}] {rt.get('roomTypeName')} ({rt.get('roomTypeCode')}) | Rate: {rp.get('ratePlanCode')} | Points: {rar.get('totalPoint')} | Allotment Qty: {qty}")
    except Exception as e:
        print("Error parsing response:", e)
        print("Raw text:", resp.text)

if __name__ == "__main__":
    test_check_room()
