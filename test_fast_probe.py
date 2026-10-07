import json
import requests
from concurrent.futures import ThreadPoolExecutor

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

access_token = tokens["access_token"]
vin3s_token = tokens["vin3s_token"]

url_mobile = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"
url_direct = "https://premium-api.product.cloudhms.io/booking/create"
url_web = "https://premium-api.product.cloudhms.io/web-vinpearl/booking/create"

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
    "Authorization": f"bearer {access_token}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

tests = []

# Test high versions
for v in ["6.0.0", "6.1.0", "6.2.0", "6.2.1", "6.2.2", "6.2.3", "6.3.0", "6.4.0", "6.5.0", "7.0.0", "8.0.0", "9.0.0", "10.0.0", "99.0.0"]:
    tests.append((f"Android {v}", url_mobile, {**base_headers, "User-Agent": f"VinHMS/vinpearl_experience_android-{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))
    tests.append((f"iOS {v}", url_mobile, {**base_headers, "User-Agent": f"VinHMS/vinpearl_experience_ios-{v}", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}))
    tests.append((f"MyVinpearl Android {v}", url_mobile, {**base_headers, "User-Agent": f"VinHMS/net.cloudhms.booking.vinpearl_android-{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))
    tests.append((f"MyVinpearl direct {v}", url_mobile, {**base_headers, "User-Agent": f"MyVinpearl/{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))
    tests.append((f"Vinpearl {v}", url_mobile, {**base_headers, "User-Agent": f"Vinpearl/{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))

# Test other URLs
tests.append(("Direct URL booking/create", url_direct, {**base_headers, "User-Agent": "VinHMS/vinpearl_experience_android-5.4.7", "X-App-Platform": "android"}))
tests.append(("Web URL web-vinpearl/booking/create", url_web, {**base_headers, "User-Agent": "Mozilla/5.0", "X-App-Platform": "web"}))

def run_one(t):
    name, u, h = t
    try:
        r = requests.post(u, json=base_payload, headers=h, timeout=6)
        text = r.text
        if "1012" not in text and "1013" not in text:
            print(f"\n🎉 FOUND MATCH! [{name}] -> Status {r.status_code}\nBody: {text}\n", flush=True)
            return True, name, r.status_code, text
        else:
            # print(f"[{name}] -> {r.status_code} | {text[:60]}", flush=True)
            return False, name, r.status_code, text
    except Exception as e:
        return False, name, 0, str(e)

print(f"Running {len(tests)} tests...", flush=True)
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(run_one, tests))

print("\n=== Summary of successful / different responses ===")
found_any = False
for ok, name, code, text in results:
    if ok:
        found_any = True
        print(f"SUCCESS [{name}] => HTTP {code} | {text}")

if not found_any:
    print("None of the standard UA/versions matched 1012 bypass. Let's inspect other headers!")
