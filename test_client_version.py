import json
import requests

with open(r'c:\Tool\BookingTour\custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']
url = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create'

base_h = {
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8',
    'Authorization': f'bearer {access_token}',
    'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}',
    'X-App-Platform': 'android'
}

vals = [
    '6.2.2', '622', '34', '1', '2', '5.4.7', '6.0.0', '6.2.0', '6.2.1', '6.2.2.0',
    'vinpearl_6.2.2', 'android_6.2.2', 'VE_ANDROID_6.2.2', '6.2.2_android'
]

for v in vals:
    h = base_h.copy()
    h['Client-Version'] = str(v)
    r = requests.post(url, headers=h, json={}, timeout=5)
    print(f"Client-Version: '{v}' -> Status: {r.status_code} | Text: {r.text[:80]}")
