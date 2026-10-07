import sys
import io
import json
import requests
from concurrent.futures import ThreadPoolExecutor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 1. Login fresh
login_url = 'https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login'
login_body = {'channel': '3', 'username': 's01nguyenth1968@gmail.com', 'password': 'Vin2026@'}
h_login = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json', 'Content-Type': 'application/json; charset=UTF-8'}
r = requests.post(login_url, json=login_body, headers=h_login)
data = r.json().get('data', {})
acc = data.get('accessToken')
vin3s = data.get('vin3sToken')
uid = data.get('userId')
owner_id = '2edde450-63f0-4805-be5b-d4104e6e720f'

url_create = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create'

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

base_h = {
    "Authorization": f"bearer {acc}",
    "Vin3S-Authorization": f"https://vin3s.au.auth0.com/api/v2 bearer {vin3s}",
    "Accept": "application/json",
    "Content-Type": "application/json; charset=UTF-8",
    "Accept-Language": "vi-VN,vi;q=0.9,en-US;q=0.8"
}

versions = ["5.4.7", "5.5.0", "5.8.0", "6.0.0", "6.2.0", "6.2.1", "6.2.2", "6.2.3", "6.3.0", "7.0.0", "8.0.0", "10.0.0", "100.0.0"]

tests = []
for v in versions:
    # Android with standard UA
    tests.append((f"Android UA-{v}", {**base_h, "User-Agent": f"VinHMS/vinpearl_experience_android-{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID"}))
    # Android with X-App-Version header matching UA
    tests.append((f"Android UA-{v} + X-App-Version", {**base_h, "User-Agent": f"VinHMS/vinpearl_experience_android-{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID", "X-App-Version": v}))
    # Android with X-AppVersion
    tests.append((f"Android UA-{v} + X-AppVersion", {**base_h, "User-Agent": f"VinHMS/vinpearl_experience_android-{v}", "X-App-Platform": "android", "X-Distribution-Channel": "VE_ANDROID", "X-AppVersion": v}))
    # iOS with UA
    tests.append((f"iOS UA-{v}", {**base_h, "User-Agent": f"VinHMS/vinpearl_experience_ios-{v}", "X-App-Platform": "ios", "X-Distribution-Channel": "VE_IOS", "X-App-Version": v}))

def run_test(t):
    name, hdrs = t
    try:
        r = requests.post(url_create, json=payload, headers=hdrs, timeout=6)
        text = r.text
        if "1012" not in text and "1013" not in text:
            print(f"\n🎉 🎉 SUCCESS: [{name}] -> Status {r.status_code}\nBody: {text}\n", flush=True)
            return True, name, r.status_code, text
        return False, name, r.status_code, text
    except Exception as e:
        return False, name, 0, str(e)

print(f"Testing {len(tests)} cases with fresh token...")
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(run_test, tests))

print("Completed testing.")
