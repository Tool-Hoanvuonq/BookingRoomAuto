import sys
import io
import json
import requests
from concurrent.futures import ThreadPoolExecutor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

access_token = tokens["access_token"]
vin3s_token = tokens["vin3s_token"]
url = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"

payload = {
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

base_h = {
    "Authorization": f"bearer {access_token}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

ua_templates = [
    # Format 1: VinHMS/<app>_<os>-<ver>
    "VinHMS/vinpearl_experience_android-6.2.2",
    "VinHMS/vinpearl_experience_android-6.2.3",
    "VinHMS/vinpearl_experience_android-6.3.0",
    "VinHMS/vinpearl_experience_android-6.4.0",
    "VinHMS/vinpearl_experience_android-7.0.0",
    "VinHMS/vinpearl_experience_android_6.2.2",
    "VinHMS/vinpearl_experience_android/6.2.2",
    "VinHMS/vinpearl_experience_android/6.2.3",
    
    # Format 2: MyVinpearl
    "VinHMS/myvinpearl_android-6.2.2",
    "VinHMS/my_vinpearl_android-6.2.2",
    "VinHMS/net.cloudhms.booking.vinpearl-6.2.2",
    "VinHMS/net.cloudhms.booking.vinpearl_android-6.2.2",
    "MyVinpearl/6.2.2 (Android 14; Pixel 7)",
    "MyVinpearl/6.2.2",
    "MyVinpearl 6.2.2",
    
    # Format 3: CloudHMS / Vinpearl App
    "Vinpearl/6.2.2 (Linux; U; Android 14)",
    "Vinpearl/6.2.2 (Android; Mobile)",
    "VinpearlExperience/6.2.2 (Android; Mobile)",
    "VinpearlExperience/6.2.2",
    "VinHMS/6.2.2",
    "VinHMS/6.2.2 (Android)",
    "VinHMS/6.2.2 (android)",
    "CloudHMS/6.2.2 (Android)",
    
    # Format 4: Standard Android App User-Agent
    "Mozilla/5.0 (Linux; Android 14; SM-S908E Build/TP1A.220624.014; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/120.0.0.0 Mobile Safari/537.36 VinHMS/vinpearl_experience_android-6.2.2",
    "Mozilla/5.0 (Linux; Android 14; SM-S908E) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36 Vinpearl/6.2.2",
    "okhttp/4.9.3",
    "okhttp/4.10.0",
    "okhttp/4.12.0",
    "Dart/3.2 (dart:io)",
    
    # Format 5: iOS variations
    "VinHMS/vinpearl_experience_ios-6.2.2",
    "VinHMS/vinpearl_experience_ios-6.2.3",
    "VinHMS/vinpearl_experience_ios-7.0.0",
    "VinHMS/vinpearl_experience_ios/6.2.2",
    "MyVinpearl/6.2.2 (iPhone; iOS 17.2; Scale/3.00)",
    "Vinpearl/6.2.2 (iPhone; iOS 17.2)",
    "Vinpearl/6.2.2 CFNetwork/1490.0.4 Darwin/23.2.0"
]

tests = []
for ua in ua_templates:
    # Android platform
    tests.append((f"Android: {ua[:40]}", {**base_h, "User-Agent": ua, "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))
    # iOS platform
    tests.append((f"iOS: {ua[:40]}", {**base_h, "User-Agent": ua, "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}))
    # With X-Amz-User-Agent
    tests.append((f"AmzUA: {ua[:35]}", {**base_h, "User-Agent": ua, "X-Amz-User-Agent": ua, "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))

def run_t(t):
    name, hdrs = t
    try:
        r = requests.post(url, json=payload, headers=hdrs, timeout=6)
        text = r.text
        if "1012" not in text and "1013" not in text and r.status_code != 403:
            print(f"\n🎉 🎉 SUCCESS FOUND! [{name}] -> Status {r.status_code}\nBody: {text}\n", flush=True)
            return True, name, r.status_code, text
        return False, name, r.status_code, text
    except Exception as e:
        return False, name, 0, str(e)

print(f"Running {len(tests)} UA regex tests...", flush=True)
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(run_t, tests))

print("Completed UA regex tests.")
