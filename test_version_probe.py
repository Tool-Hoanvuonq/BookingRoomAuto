import json
import requests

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

base_headers = {
    "Authorization": f"bearer {access_token}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

# Test different variations of User-Agent and headers
test_cases = [
    ("Default Android 5.4.7", {"User-Agent": "VinHMS/vinpearl_experience_android-5.4.7", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 5.5.0", {"User-Agent": "VinHMS/vinpearl_experience_android-5.5.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 5.6.0", {"User-Agent": "VinHMS/vinpearl_experience_android-5.6.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 5.8.0", {"User-Agent": "VinHMS/vinpearl_experience_android-5.8.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 6.0.0", {"User-Agent": "VinHMS/vinpearl_experience_android-6.0.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 6.1.0", {"User-Agent": "VinHMS/vinpearl_experience_android-6.1.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 7.0.0", {"User-Agent": "VinHMS/vinpearl_experience_android-7.0.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("Android 10.0.0", {"User-Agent": "VinHMS/vinpearl_experience_android-10.0.0", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}),
    ("iOS 5.4.7", {"User-Agent": "VinHMS/vinpearl_experience_ios-5.4.7", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("iOS 5.5.0", {"User-Agent": "VinHMS/vinpearl_experience_ios-5.5.0", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("iOS 6.0.0", {"User-Agent": "VinHMS/vinpearl_experience_ios-6.0.0", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("iOS 7.0.0", {"User-Agent": "VinHMS/vinpearl_experience_ios-7.0.0", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS"}),
    ("Web Platform", {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "X-App-Platform": "web", "X-Distribution-Channel": "WEB"}),
    ("No Platform header", {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}),
    ("Custom version header 5.5.0", {"User-Agent": "VinHMS/vinpearl_experience_android-5.4.7", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID", "app-version": "5.5.0"}),
    ("vinpearl-app-version", {"User-Agent": "VinHMS/vinpearl_experience_android-5.4.7", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID", "version": "5.5.0"}),
]

for name, custom_hdrs in test_cases:
    h = {**base_headers, **custom_hdrs}
    try:
        r = requests.post(url, json=payload, headers=h, timeout=10)
        print(f"[{name}] -> Status: {r.status_code} | Body: {r.text[:200]}")
    except Exception as e:
        print(f"[{name}] -> Exception: {e}")
