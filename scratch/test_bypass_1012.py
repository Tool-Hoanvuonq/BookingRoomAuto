import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, ".")
sys.path.insert(0, "custom_booking_tool")

import json
import requests
from custom_booking_tool.api.client import HttpClient
from custom_booking_tool.api.auth_service import AuthService

http_client = HttpClient()
auth = AuthService(http_client)

print("1. Logging in to get FRESH tokens...")
ok, msg, tokens = auth.login("s01nguyenth1968@gmail.com", "Vin2026@")
print(f"Login result: {ok}, message: {msg}")
if not ok or not tokens:
    print("Failed to login!")
    sys.exit(1)

acc = tokens["access_token"]
vin = tokens["vin3s_token"]
user_id = tokens.get("user_id", "")
print(f"Tokens obtained. UserID: {user_id}")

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
            ]
        }
    ],
    "villaInfo": {
        "point": 20,
        "stayNight": 1,
        "userEmail": "s01nguyenth1968@gmail.com",
        "userId": user_id,
        "villaOwnerId": "2edde450-63f0-4805-be5b-d4104e6e720f"
    }
}

base_auth_h = {
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8",
    "Authorization": f"bearer {acc}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin}"
}

test_configs = [
    ("Default Android 6.2.2", {"User-Agent": "VinHMS/vinpearl_experience_android-6.2.2", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("iOS 6.2.2", {"User-Agent": "VinHMS/vinpearl_experience_ios-6.2.2", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("iOS 6.3.0", {"User-Agent": "VinHMS/vinpearl_experience_ios-6.3.0", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("Web Portal", {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "X-App-Platform": "web"}),
    ("Android 6.3.0", {"User-Agent": "VinHMS/vinpearl_experience_android-6.3.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 7.0.0", {"User-Agent": "VinHMS/vinpearl_experience_android-7.0.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 8.0.0", {"User-Agent": "VinHMS/vinpearl_experience_android-8.0.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("No Platform header", {"User-Agent": "VinHMS/vinpearl_experience_android-6.2.2"}),
    ("okhttp/4.9.3", {"User-Agent": "okhttp/4.9.3", "X-App-Platform": "android"}),
]

print("\n2. Testing Header Variations against /booking/create...")
for name, cfg in test_configs:
    h = {**base_auth_h, **cfg}
    try:
        r = requests.post(url, json=base_payload, headers=h, timeout=10)
        print(f"[{name}] -> HTTP {r.status_code} | {r.text[:250]}")
    except Exception as e:
        print(f"[{name}] -> Exception: {e}")
