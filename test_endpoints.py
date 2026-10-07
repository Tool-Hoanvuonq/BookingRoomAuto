import json
import requests

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

access_token = tokens["access_token"]
vin3s_token = tokens["vin3s_token"]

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

headers = {
    "Authorization": f"bearer {access_token}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

endpoints = [
    ("cloudhms mobile create", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"),
    ("cloudhms b2c create", "https://premium-api.product.cloudhms.io/b2c-vinpearl/booking/create"),
    ("cloudhms web create", "https://premium-api.product.cloudhms.io/web-vinpearl/booking/create"),
    ("cloudhms portal create", "https://premium-api.product.cloudhms.io/portal-vinpearl/booking/create"),
    ("cloudhms owner create", "https://premium-api.product.cloudhms.io/owner-vinpearl/booking/create"),
    ("cloudhms direct create", "https://premium-api.product.cloudhms.io/booking/create"),
    ("cloudhms mobile v2 create", "https://premium-api.product.cloudhms.io/mobile-vinpearl/v2/booking/create"),
    ("cloudhms mobile booking create-new", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create-new"),
    ("cloudhms mobile booking create-booking", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create-booking"),
    ("cloudhms mobile booking direct", "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking"),
]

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

for name, u in endpoints:
    try:
        r = requests.post(u, json=base_payload, headers=base_headers, timeout=5)
        print(f"[{name}] -> HTTP {r.status_code} | {r.text[:120]}")
    except Exception as e:
        print(f"[{name}] -> Err: {e}")
