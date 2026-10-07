import requests, json

login_url = 'https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login'
login_body = {
    'channel': '3',
    'username': 's01nguyenth1968@gmail.com',
    'password': 'Vin2026@'
}
h_login = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8',
    'Origin': 'https://vinpearl.com',
    'Referer': 'https://vinpearl.com/'
}
r = requests.post(login_url, json=login_body, headers=h_login)
data = r.json().get('data', {})
acc = data.get('accessToken')
vin3s = data.get('vin3sToken')
uid = data.get('userId')

# Check villa owner with fresh token
url_owner = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/villa-owner?isIncludedNextYear=true'
h_hms = {
    'User-Agent': 'VinHMS/vinpearl_experience_android-5.4.7',
    'X-App-Platform': 'android',
    'X-Distribution-Channel': 'VE_ANDROID',
    'Authorization': f'bearer {acc}',
    'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s}',
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8'
}
r_o = requests.get(url_owner, headers=h_hms)
owners = r_o.json().get('data', [])
print(f"Found {len(owners)} villa owners.")
for idx, o in enumerate(owners):
    print(f"  Owner #{idx}: villaOwnerId={o.get('villaOwnerId')}, validYear={o.get('validYear')}, villaId={o.get('villaId')}")

# Select 2026 owner
target_owner = None
for o in owners:
    if o.get('validYear') == 2026:
        target_owner = o.get('villaOwnerId')
        break
if not target_owner and owners:
    target_owner = owners[len(owners)//2].get('villaOwnerId')

print("Selected 2026 Villa Owner ID:", target_owner)

# Search rooms to get live allotment
url_search = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/get-multiple-room-availability-with-paging-new'
search_body = {
    'pageIndex': 0,
    'pageSize': 1000,
    'propertyCode': 'VPRSHL',
    'request': {
        'arrivalDate': '2026-12-09',
        'departureDate': '2026-12-10',
        'benefitTypeString': '',
        'includePoint': True,
        'isSkPromotion': True,
        'propertyID': '9f474bc1-62f4-666b-1c63-7e7330412cfd',
        'requestorId': uid,
        'villaOwnerId': target_owner,
        'roomOccupancies': [{'indexOf': 0, 'numberOfAdult': 1, 'numberOfChild': 0, 'numberOfInfant': 0, 'roomIndex': 0, 'totalOccupancy': 1, 'totalQuantity': 1}]
    }
}
r_search = requests.post(url_search, json=search_body, headers=h_hms)
s_data = r_search.json().get('data', {})
m_rates = s_data.get('multipleRoomRates', [])
print(f"Found {len(m_rates)} room rates from search.")

target_rate = None
for m in m_rates:
    rates = m.get('rates', [])
    for rt in rates:
        allots = rt.get('allotments', [])
        for al in allots:
            if al.get('available', 0) > 0:
                target_rate = {
                    'room_type_code': m.get('roomTypeCode'),
                    'room_type_name': m.get('roomTypeName'),
                    'room_type_ref_id': m.get('roomTypeRefID'),
                    'rate_plan_code': rt.get('ratePlanCode'),
                    'rate_plan_ref_id': rt.get('ratePlanRefID'),
                    'allotment_id': al.get('allotmentId'),
                    'point': al.get('point', 20),
                    'total_amount': al.get('totalAmount', 2379000.0)
                }
                break
        if target_rate:
            break
    if target_rate:
        break

print("Target Rate:", json.dumps(target_rate, indent=2))

if target_rate:
    # Test creating booking with fresh token!
    booking_payload = {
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
              "allotmentId": target_rate["allotment_id"],
              "ratePlanCode": target_rate["rate_plan_code"],
              "ratePlanRefID": target_rate["rate_plan_ref_id"],
              "roomTypeCode": target_rate["room_type_code"],
              "roomTypeName": target_rate["room_type_name"],
              "roomTypeRefID": target_rate["room_type_ref_id"],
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
            "amount": float(target_rate["total_amount"]),
            "currencyCode": "VND"
          }
        }
      ],
      "villaInfo": {
        "point": int(target_rate["point"]),
        "stayNight": 1,
        "userEmail": "s01nguyenth1968@gmail.com",
        "userId": uid,
        "villaOwnerId": target_owner
      }
    }
    
    url_create = "https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create"
    r_c = requests.post(url_create, json=booking_payload, headers=h_hms)
    print("\nBooking Create HTTP Status:", r_c.status_code)
    print("Booking Create Response Body:", r_c.text)
