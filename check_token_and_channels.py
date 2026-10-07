import sys
import io
import json
import base64
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

access_token = tokens["access_token"]
vin3s_token = tokens["vin3s_token"]

# --- BƯỚC 1: GIẢI MÃ TOKEN (JWT) XEM NÓ CÓ KẸP VERSION CŨ KHÔNG ---
print("=" * 20 + " [DECODE ACCESS_TOKEN] " + "=" * 20)
try:
    payload_b64 = access_token.split('.')[1]
    payload_b64 += '=' * (-len(payload_b64) % 4)
    claims = json.loads(base64.b64decode(payload_b64).decode('utf-8'))
    for k, v in claims.items():
        if any(x in k.lower() for x in ['ver', 'plat', 'app', 'client', 'device']):
            print(f"-> PHÁT HIỆN METADATA: {k} = {v}")
    print(f"Toàn bộ claims access_token: {json.dumps(claims, indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"Không decode được JWT access_token: {e}")

print("\n" + "=" * 20 + " [DECODE VIN3S_TOKEN] " + "=" * 20)
try:
    payload_b64 = vin3s_token.split('.')[1]
    payload_b64 += '=' * (-len(payload_b64) % 4)
    claims_v3 = json.loads(base64.b64decode(payload_b64).decode('utf-8'))
    print(f"Toàn bộ claims vin3s_token: {json.dumps(claims_v3, indent=2, ensure_ascii=False)}")
except Exception as e:
    print(f"Không decode được JWT vin3s_token: {e}")


# --- BƯỚC 2: TEST PHÁ VÒNG KIM CÔ VE_ANDROID ---
url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"

base_payload = {
  "arrivalDate": "2026-12-09T00:00:00Z",
  "departureDate": "2026-12-10T00:00:00Z",
  "benefitTypeString": "None",
  "distributionChannel": "402e1fd7-8d21-4383-9e85-6a18a2aa8844",
  "propertyCode": "VPRSHL",
  "propertyId": "9f474bc1-62f4-666b-1c63-7e7330412cfd",
  "reservations": [
    {
      "benefitTypeString": "None",
      "isPackagesSpecified": False,
      "isProfilesSpecified": True,
      "isRoomRatesSpecified": True,
      "isSpecialRequestSpecified": True,
      "profiles": [
        {
          "dbId": "",
          "email": "s01nguyenth1968@gmail.com",
          "firstName": "Minh",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "Tran",
          "nationality": "VN",
          "phoneNumber": "+84901234567",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Booker",
          "referenceIds": [
            {"name": "phone", "value": "901234567"},
            {"name": "phoneCode", "value": "84"}
          ]
        },
        {
          "dbId": "",
          "email": "s01nguyenth1968@gmail.com",
          "firstName": "Minh",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "Tran",
          "nationality": "VN",
          "phoneNumber": "+84901234567",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Guest",
          "referenceIds": [
            {"name": "phone", "value": "901234567"},
            {"name": "phoneCode", "value": "84"}
          ]
        }
      ],
      "roomOccupancy": {
        "numberOfAdult": 1,
        "numberOfChild": 0,
        "numberOfInfant": 0
      },
      "roomRates": [
        {
          "allotmentId": "04ed8c78-c5e2-423e-80b6-0313e8396685",
          "ratePlanCode": "VCBBCD",
          "ratePlanRefID": "797d1027-993b-4811-bd10-f407d269642b",
          "roomTypeCode": "KDLN",
          "roomTypeName": "Deluxe King",
          "roomTypeRefID": "591765a2-536c-a02b-3ff0-8c2baf514f2e",
          "stayDate": "2026-12-09T00:00:00Z"
        }
      ],
      "specialRequests": [
        {
          "requestContent": " ",
          "requestType": "BookerInstruction"
        }
      ],
      "totalAmount": {
        "amount": 2379000.0,
        "currencyCode": "VND"
      }
    }
  ],
  "villaInfo": {
    "point": 20,
    "stayNight": 1,
    "userEmail": "s01nguyenth1968@gmail.com",
    "userId": "2ab015ad-cb23-43da-a1c3-ba92dc0a93c6",
    "villaOwnerId": "6f7a1b12-0ba9-4b39-8c2e-5fc4e2067aac"
  }
}

test_combos = [
    # Case A: Cắt sạch mọi dấu vết Android ở Header
    (
        "Cắt sạch header Android (Dùng iOS sạch 6.2.2)",
        {
            "Authorization": f"bearer {access_token}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "User-Agent": "VinHMS/vinpearl_experience_ios-6.2.2",
            "X-App-Platform": "ios",
            "X-Distribution-Channel": "VE_IOS",
            "App-Version": "6.2.2"
        },
        base_payload
    ),
    # Case B: User-Agent đúng chuẩn phiên bản mới nhất của App Vinpearl Android
    (
        "Android UA chuẩn 6.2.2 (Cả 3 chỗ đồng bộ 6.2.2)",
        {
            "Authorization": f"bearer {access_token}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
            "X-App-Platform": "android",
            "X-Distribution-Channel": "VE_ANDROID",
            "App-Version": "6.2.2",
            "x-app-version": "6.2.2"
        },
        base_payload
    ),
    # Case C: Bỏ trường distributionChannel trong payload
    (
        "Bỏ distributionChannel trong body",
        {
            "Authorization": f"bearer {access_token}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
            "X-App-Platform": "android",
            "X-Distribution-Channel": "VE_ANDROID",
            "App-Version": "6.2.2"
        },
        {k: v for k, v in base_payload.items() if k != "distributionChannel"}
    ),
    # Case D: Thử distributionChannel rỗng hoặc UUID khác
    (
        "distributionChannel rỗng",
        {
            "Authorization": f"bearer {access_token}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "User-Agent": "VinHMS/vinpearl_experience_android-6.2.2",
            "X-App-Platform": "android",
            "X-Distribution-Channel": "VE_ANDROID",
            "App-Version": "6.2.2"
        },
        {**base_payload, "distributionChannel": ""}
    )
]

print("\n" + "=" * 20 + " [TEST COMBOS] " + "=" * 20)
for name, hdrs, pld in test_combos:
    try:
        r = requests.post(url, json=pld, headers=hdrs, timeout=8)
        print(f"[{name}] => HTTP {r.status_code} | {r.text[:180]}")
    except Exception as e:
        print(f"[{name}] => Err: {e}")
