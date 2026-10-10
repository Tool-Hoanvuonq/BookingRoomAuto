import json
import requests

with open(r'c:\Tool\BookingTour\custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']

url = 'https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create'

test_cases = [
    # 0. Hiện tại
    {'name': 'current_547', 'User-Agent': 'VinHMS/vinpearl_experience_android-5.4.7', 'X-App-Platform': 'android'},
    # 1. Bump version 6.2.2
    {'name': 'ua_622', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'X-App-Platform': 'android'},
    # 2. x-app-version: 6.2.2
    {'name': 'x_app_version', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'x-app-version': '6.2.2'},
    # 3. app-version: 6.2.2
    {'name': 'app_version_hdr', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'app-version': '6.2.2'},
    # 4. App-Version: 6.2.2
    {'name': 'App_Version_upper', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'App-Version': '6.2.2'},
    # 5. X-App-Version: 6.2.2
    {'name': 'X_App_Version_upper', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'X-App-Version': '6.2.2'},
    # 6. version: 6.2.2
    {'name': 'version_hdr', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'version': '6.2.2'},
    # 7. No X-App-Platform
    {'name': 'no_platform', 'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2', 'X-Distribution-Channel': 'VE_ANDROID'},
    # 8. Web browser UA
    {'name': 'web_ua', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36', 'X-App-Platform': 'web'},
    # 9. Pure Chrome UA
    {'name': 'chrome_only', 'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'},
]

for i, tc in enumerate(test_cases):
    name = tc.pop('name')
    h = {
        'Accept': 'application/json',
        'Content-Type': 'application/json; charset=UTF-8',
        'Authorization': f'bearer {access_token}',
        'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}'
    }
    h.update(tc)
    try:
        r = requests.post(url, headers=h, json={}, timeout=6)
        print(f"Test {i} [{name}] -> {r.status_code} | {r.text[:120]}")
    except Exception as e:
        print(f"Test {i} [{name}] Err: {e}")
