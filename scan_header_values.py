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

header_names = [
    'X-App-Version', 'x-app-version', 'App-Version', 'app-version',
    'X-Version', 'x-version', 'Version', 'version',
    'X-Client-Version', 'x-client-version', 'Client-Version', 'client-version',
    'X-Build-Number', 'x-build-number', 'Build-Number', 'build-number',
    'X-Build-Version', 'x-build-version', 'Build-Version', 'build-version',
    'X-App-Build', 'x-app-build', 'App-Build',
    'X-Version-Code', 'x-version-code', 'Version-Code', 'version-code',
    'X-App-Version-Code', 'x-app-version-code',
    'X-Platform-Version', 'x-platform-version',
    'AppVersion', 'ClientVersion', 'BuildVersion', 'VersionCode',
    'x-vinpearl-version', 'X-Vinpearl-Version', 'x-cloudhms-version'
]

test_values = [
    '6.2.2', '622', '6.2.2.0', '1', '100', '6.2.2-prod', '6.2.2 (622)', '6.2.2(1)', '34', '14'
]

found = False
for h_name in header_names:
    if found: break
    for val in test_values:
        h = base_h.copy()
        h[h_name] = str(val)
        try:
            r = requests.post(url, headers=h, json={}, timeout=4)
            resp = r.json()
            err_code = resp.get('errors', [{}])[0].get('code')
            if err_code != '1012':
                print(f"!!! SUCCESS / CHANGED !!! Header '{h_name}': '{val}' -> Code: {err_code} | Text: {r.text[:100]}")
                found = True
                break
        except Exception:
            pass

if not found:
    print("Done scanning single headers, still 1012.")
