import json
import requests

with open(r'c:\Tool\BookingTour\custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']
url = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create'

# Lấy chính xác payload đặt phòng của user từ log
full_payload = {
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
          "referenceIds": [
            {
              "name": "phone",
              "value": "908072486"
            },
            {
              "name": "phoneCode",
              "value": "84"
            }
          ]
        },
        {
          "dbId": "",
          "email": "abc@gmail.com",
          "firstName": "s",
          "gender": "other",
          "identityID": "00000000-0000-0000-0000-000000000000",
          "lastName": "t",
          "nationality": "VN",
          "phoneNumber": "+849067967678",
          "profileRefID": "00000000-0000-0000-0000-000000000000",
          "profileType": "Guest",
          "referenceIds": [
            {
              "name": "phone",
              "value": "9067967678"
            },
            {
              "name": "phoneCode",
              "value": "84"
            }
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
  "specialRequests": [],
  "villaInfo": {
    "point": 20,
    "stayNight": 1,
    "userEmail": "huynhsonghuong1604@gmail.com",
    "userId": "08db08b6-15c2-64ef-8052-a06fa96bcbfe",
    "villaOwnerId": "98c78653-1bca-4767-8cf0-cd7dac4949a9"
  }
}

cases = [
    # 1. UA 6.2.2 chuẩn APK
    {
        'desc': 'APK Headers 6.2.2',
        'headers': {
            'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2',
            'Accept-Language': 'vi',
            'X-App-Platform': 'android',
            'X-Device-Model': 'Samsung SM-S908E',
            'Accept': 'application/json',
            'Content-Type': 'application/json; charset=UTF-8',
            'Authorization': f'bearer {access_token}',
            'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}'
        }
    },
    # 2. UA 5.4.7 (cũ)
    {
        'desc': 'Old UA 5.4.7',
        'headers': {
            'User-Agent': 'VinHMS/vinpearl_experience_android-5.4.7',
            'Accept-Language': 'vi-VN,vi;q=0.9',
            'X-App-Platform': 'android',
            'X-Distribution-Channel': 'VE_ANDROID',
            'Accept': 'application/json',
            'Content-Type': 'application/json; charset=UTF-8',
            'Authorization': f'bearer {access_token}',
            'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}'
        }
    }
]

for c in cases:
    print('Testing:', c['desc'])
    r = requests.post(url, headers=c['headers'], json=full_payload, timeout=6)
    print('Status:', r.status_code)
    print('Response:', r.text)
