import sys
import io
import json
import base64
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Login endpoint
LOGIN_URL = "https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login"
BOOKING_URL = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"

email = "s01nguyenth1968@gmail.com"
password = "Vin2026@"

headers_login = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/json; charset=UTF-8",
    "Origin": "https://vinpearl.com",
    "Referer": "https://vinpearl.com/"
}

# Payload mẫu để test đặt phòng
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

channels_to_test = [
    "1", "2", "3", "4", "5", "WEB", "PORTAL", "B2C", "B2B", "MOBILE", "OWNER", "VILLA_OWNER"
]

print("=" * 20 + " [TESTING LOGIN CHANNELS] " + "=" * 20)

for ch in channels_to_test:
    login_body = {
        "channel": ch,
        "username": email,
        "password": password
    }
    try:
        r_log = requests.post(LOGIN_URL, json=login_body, headers=headers_login, timeout=10)
        if r_log.status_code != 200:
            print(f"[Login Channel {ch}] -> HTTP {r_log.status_code}")
            continue
        data = r_log.json().get("data", {})
        acc_tok = data.get("accessToken")
        vin3s_tok = data.get("vin3sToken")
        
        if not acc_tok:
            print(f"[Login Channel {ch}] -> No access token in response")
            continue
            
        # Decode claim
        b64 = acc_tok.split('.')[1]
        b64 += '=' * (-len(b64) % 4)
        claims = json.loads(base64.b64decode(b64).decode('utf-8'))
        claim_channel = claims.get("Channel")
        print(f"\n[Login Channel '{ch}'] -> OK! Token Claim 'Channel': {claim_channel}")
        
        # Test calling booking/create with this token!
        # Test with Android headers
        h_android = {
            "User-Agent": "VinHMS/vinpearl_experience_android-5.4.7",
            "X-App-Platform": "android",
            "X-Distribution-Channel": "VE_ANDROID",
            "Authorization": f"bearer {acc_tok}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_tok}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
        }
        r_book = requests.post(BOOKING_URL, json=base_payload, headers=h_android, timeout=10)
        print(f"  -> Booking Android Headers: HTTP {r_book.status_code} | {r_book.text[:120]}")

        # Test with iOS headers
        h_ios = {
            "User-Agent": "VinHMS/vinpearl_experience_ios-5.4.7",
            "X-App-Platform": "ios",
            "X-Distribution-Channel": "VE_IOS",
            "Authorization": f"bearer {acc_tok}",
            "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_tok}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=UTF-8",
            "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
        }
        r_book_ios = requests.post(BOOKING_URL, json=base_payload, headers=h_ios, timeout=10)
        print(f"  -> Booking iOS Headers: HTTP {r_book_ios.status_code} | {r_book_ios.text[:120]}")

    except Exception as e:
        print(f"[Login Channel {ch}] -> Exception: {e}")
