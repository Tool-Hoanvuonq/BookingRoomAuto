import sys
import io
import json
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

with open("custom_booking_tool/data/session_tokens.json", "r") as f:
    tokens = json.load(f)

# Login fresh with mobile channel
login_url = 'https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login'
login_body = {'channel': '3', 'username': 's01nguyenth1968@gmail.com', 'password': 'Vin2026@'}
h_login = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json', 'Content-Type': 'application/json; charset=UTF-8'}
r = requests.post(login_url, json=login_body, headers=h_login)
data = r.json().get('data', {})
acc = data.get('accessToken')
vin3s = data.get('vin3sToken')
uid = data.get('userId')
owner_id = '2edde450-63f0-4805-be5b-d4104e6e720f'

headers_from_app = {
    "user-agent": "VinHMS/vinpearl_experience_android-6.2.2",
    "accept-language": "vi-VN",
    "x-app-platform": "android",
    "x-device-model": "Redmi 23078RKD5C",
    "accept": "application/json",
    "vin3s-authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s}",
    "authorization": f"bearer {acc}",
    "content-type": "application/json; charset=UTF-8"
}

# Step 1: verify-availability (Flow #112)
url_verify = "https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner/verify-availability"
verify_body = {
  "arrivalDate": "2026-12-09T07:00:00Z",
  "los": 1,
  "point": -20,
  "stayNight": -1,
  "userEmail": "s01nguyenth1968@gmail.com",
  "villaOwnerId": owner_id
}
r_ver = requests.post(url_verify, json=verify_body, headers=headers_from_app)
print(f"Step 1: verify-availability -> HTTP {r_ver.status_code} | {r_ver.text}")

# Step 2: Test booking/create with the exact app headers
url_create = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"
payload_booking = {
  "arrivalDate": "2026-12-09T07:00:00Z",
  "departureDate": "2026-12-10T07:00:00Z",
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
          "referenceIds": [{"name": "phone", "value": "901234567"}, {"name": "phoneCode", "value": "84"}]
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
          "referenceIds": [{"name": "phone", "value": "901234567"}, {"name": "phoneCode", "value": "84"}]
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
  "villaInfo": {
    "point": 20,
    "stayNight": 1,
    "userEmail": "s01nguyenth1968@gmail.com",
    "userId": uid,
    "villaOwnerId": owner_id
  }
}

r_bk = requests.post(url_create, json=payload_booking, headers=headers_from_app)
print(f"Step 2: booking/create -> HTTP {r_bk.status_code} | {r_bk.text}")
