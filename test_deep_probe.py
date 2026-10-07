import json
import requests
from concurrent.futures import ThreadPoolExecutor

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

access_token = tokens["access_token"]
vin3s_token = tokens["vin3s_token"]

url_base = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"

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

base_headers = {
    "User-Agent": "VinHMS/vinpearl_experience_android-5.4.7",
    "X-App-Platform": "android",
    "X-Distribution-Channel": "VE_ANDROID",
    "Authorization": f"bearer {access_token}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

tests = []

# 1. Query Params
for q in [
    "?appVersion=6.2.2", "?version=6.2.2", "?v=6.2.2", "?app_version=6.2.2",
    "?appVersion=6.2.2&platform=android", "?version=6.2.2&platform=android",
    "?appVersion=6.2.2&channel=VE_ANDROID", "?buildNumber=6220",
    "?appVersion=100.0.0", "?version=100.0.0"
]:
    tests.append((f"Query: {q}", url_base + q, base_headers, base_payload))

# 2. Payload Fields
for k, v in [
    ("appVersion", "6.2.2"), ("app_version", "6.2.2"), ("version", "6.2.2"),
    ("clientVersion", "6.2.2"), ("buildNumber", 6220), ("buildVersion", "6.2.2"),
    ("platform", "android"), ("appPlatform", "android"), ("source", "VE_ANDROID"),
    ("appVersion", "100.0.0"), ("version", "100.0.0")
]:
    p = {**base_payload, k: v}
    tests.append((f"Payload field: {k}={v}", url_base, base_headers, p))

# 3. HTTP Header Variations
header_keys = [
    "x-app-version", "X-App-Version", "App-Version", "app-version",
    "x-version", "X-Version", "Version", "version",
    "x-client-version", "X-Client-Version", "Client-Version", "client-version",
    "x-build-version", "X-Build-Version", "x-build-number",
    "x-vinpearl-version", "X-Vinpearl-Version", "x-hms-version",
    "appVersion", "clientVersion", "AppVersion", "ClientVersion",
    "X-Mobile-Version", "x-mobile-version", "X-App-Build",
    "x-device-id", "X-Device-Id", "device-id", "DeviceId"
]

for hk in header_keys:
    for val in ["6.2.2", "6.2.1", "100.0.0"]:
        h = {**base_headers, hk: val}
        tests.append((f"Header: {hk}={val}", url_base, h, base_payload))

def run_test(t):
    name, u, h, p = t
    try:
        r = requests.post(u, json=p, headers=h, timeout=6)
        text = r.text
        if "1012" not in text and "1013" not in text:
            print(f"\n🎉 SUCCESS / BYPASS FOUND: [{name}] -> Status {r.status_code}\nBody: {text}\n", flush=True)
            return True, name, r.status_code, text
        return False, name, r.status_code, text
    except Exception as e:
        return False, name, 0, str(e)

print(f"Testing {len(tests)} cases...", flush=True)
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(run_test, tests))

print("\nFinished testing.")
