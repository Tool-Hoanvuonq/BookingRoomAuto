import json
import requests
import time
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'custom_booking_tool'))
from api.signature_service import signature_service

with open(r'custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']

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

# 1. Tao chu ky SignatureBtb chinh xac
payload_str = json.dumps(payload, separators=(',', ':'))
sig_obj = signature_service.build_signature_btb(payload_str)
sig = json.dumps(sig_obj)

# Ghi payload vao file json tren Redfinger de tranh loi escape shell
save_cmd = f"echo '{payload_str}' > /data/data/com.termux/files/home/booking_req.json"
requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': save_cmd}, timeout=15)

# Chay curl tren Redfinger
curl_cmd = (
    "curl -s -X POST https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create "
    "-H 'Content-Type: application/json; charset=UTF-8' "
    "-H 'Accept: application/json' "
    f"-H 'Authorization: bearer {access_token}' "
    f"-H 'Vin3S-Authorization: https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}' "
    "-H 'User-Agent: VinHMS/vinpearl_experience_android-6.2.2 (Build 2011261968; Android 12; SM-A115F)' "
    "-H 'X-App-Platform: android' "
    "-H 'X-App-Version: 6.2.2' "
    "-H 'X-Device-Model: SM-A115F' "
    "-H 'X-OS-Version: 12' "
    f"-H 'SignatureBtb: {sig}' "
    "--data-binary '@/data/data/com.termux/files/home/booking_req.json'"
)

print("[*] Gui lenh call API truc tiep tu Redfinger...")
r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': curl_cmd}, timeout=15)
print("[*] Ket qua tra ve tu Redfinger:")
print(r.json().get('result', {}).get('output', ''))
