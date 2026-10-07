import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, ".")
sys.path.insert(0, "custom_booking_tool")

import json
from curl_cffi import requests as cfreq

with open("custom_booking_tool/data/session_tokens.json", "r", encoding="utf-8") as f:
    tokens = json.load(f)

acc = tokens["access_token"]
vin = tokens["vin3s_token"]
user_id = tokens.get("user_id", "")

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

session = cfreq.Session(impersonate="chrome120")

versions_to_test = [
    "6.2.2",
    "6.20.0",
    "7.0.0",
    "7.1.0",
    "8.0.0",
    "9.0.0",
    "10.0.0"
]

print("=== TESTING CURL_CFFI TLS IMPERSONATION WITH ADVANCED VERSIONS ===")
for ver in versions_to_test:
    h = {
        **base_auth_h,
        "User-Agent": f"VinHMS/vinpearl_experience_android-{ver}",
        "X-App-Platform": "android",
        "x-app-version": ver,
        "x-device-model": "Redmi 23078RKD5C",
        "X-Distribution-Channel": "VE_ANDROID"
    }
    try:
        r = session.post(url, json=base_payload, headers=h, timeout=10)
        print(f"Android {ver} -> HTTP {r.status_code} | {r.text[:300]}")
    except Exception as e:
        print(f"Android {ver} -> Err: {e}")

    h_ios = {
        **base_auth_h,
        "User-Agent": f"VinHMS/vinpearl_experience_ios-{ver}",
        "X-App-Platform": "ios",
        "x-app-version": ver,
        "x-device-model": "iPhone15,2",
        "X-Distribution-Channel": "VE_IOS"
    }
    try:
        r_ios = session.post(url, json=base_payload, headers=h_ios, timeout=10)
        print(f"iOS {ver} -> HTTP {r_ios.status_code} | {r_ios.text[:300]}")
    except Exception as e:
        print(f"iOS {ver} -> Err: {e}")
