import json
import requests

with open(r'c:\Tool\BookingTour\custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']
url = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create'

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
          "email": "huynhsonghuong1604@gmail.com",
          "firstName": "Tan Thinh",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "Huynh",
          "nationality": "VN",
          "phoneNumber": "+84908072486",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Booker",
          "referenceIds": [{"name": "phone", "value": "908072486"}, {"name": "phoneCode", "value": "84"}]
        }
      ],
      "roomOccupancy": {"numberOfAdult": 1, "numberOfChild": 0, "numberOfInfant": 0},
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
      "specialRequests": [{"requestContent": " ", "requestType": "BookerInstruction"}],
      "totalAmount": {"amount": 2379000.0, "currencyCode": "VND"}
    }
  ],
  "specialRequests": [],
  "villaInfo": {
    "point": 20,
    "stayNight": 1,
    "userEmail": "huynhsonghuong1604@gmail.com",
    "userId": "08db08b6-15c2-64ef-8052-a06fa96bcbfe",
    "villaOwnerId": "98c78653-1bca-4767-8cf0-cd7dac4949a9"
  }
}

base_h = {
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8',
    'Authorization': f'bearer {access_token}',
    'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}'
}

# Các bộ headers thử nghiệm
trials = [
    # 1. Chuẩn OkHttp / Android thật
    {
        'desc': 'Real OkHttp Android',
        'h': {
            'User-Agent': 'okhttp/4.9.3',
            'X-App-Platform': 'android',
            'X-App-Version': '6.2.2',
            'X-Device-Model': 'Samsung SM-S908E',
            'X-OS-Version': '14',
            'App-Version': '6.2.2',
        }
    },
    # 2. Dalvik User-Agent
    {
        'desc': 'Dalvik Android UA',
        'h': {
            'User-Agent': 'Dalvik/2.1.0 (Linux; U; Android 14; SM-S908E Build/UP1A.231005.007)',
            'X-App-Platform': 'android',
            'X-App-Version': '6.2.2',
        }
    },
    # 3. Native App format (VinHMS không có prefix hoặc có build)
    {
        'desc': 'VinHMS with build',
        'h': {
            'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2 (Build 622; Android 14; SM-S908E)',
            'X-App-Platform': 'android',
        }
    },
    # 4. Standard App Version formats
    {
        'desc': 'Version headers combination',
        'h': {
            'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2',
            'X-App-Platform': 'android',
            'x-app-version': '6.2.2',
            'x-version': '6.2.2',
            'x-client-version': '6.2.2',
            'x-build-number': '622',
            'x-device-os': 'android',
            'x-device-os-version': '14',
        }
    },
    # 5. iOS app chuẩn mới
    {
        'desc': 'iOS standard',
        'h': {
            'User-Agent': 'MyVinpearl/6.2.2 (net.cloudhms.booking.vinpearl; build:622; iOS 18.0)',
            'X-App-Platform': 'ios',
            'X-App-Version': '6.2.2',
            'X-Device-Model': 'iPhone16,1',
            'App-Version': '6.2.2',
            'Os-Version': '18.0',
            'Platform': 'iOS',
        }
    }
]

for t in trials:
    h = base_h.copy()
    h.update(t['h'])
    r = requests.post(url, headers=h, json=payload, timeout=5)
    print(f"[{t['desc']}] -> Status: {r.status_code} | Body: {r.text[:100]}")
