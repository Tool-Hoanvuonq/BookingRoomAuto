import sys
import io
import json
import requests
from concurrent.futures import ThreadPoolExecutor

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

login_url = 'https://booking-identity-api.vinpearl.com/api/frontend/externallogin/login'
login_body = {'channel': '3', 'username': 's01nguyenth1968@gmail.com', 'password': 'Vin2026@'}
h_login = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json', 'Content-Type': 'application/json; charset=UTF-8'}
r = requests.post(login_url, json=login_body, headers=h_login)
data = r.json().get('data', {})
acc = data.get('accessToken')
vin3s = data.get('vin3sToken')

h_hms = {
    'User-Agent': 'VinHMS/vinpearl_experience_android-5.4.7',
    'X-App-Platform': 'android',
    'X-Distribution-Channel': 'VE_ANDROID',
    'Authorization': f'bearer {acc}',
    'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s}',
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8'
}

base_paths = [
    '/mobile-vinpearl',
    '/myvinpearl',
    '/my-vinpearl',
    '/app-vinpearl',
    '/vinpearl-app',
    '/vinpearl-experience',
    '/vpt-vinpearl',
    '/vinpearl',
    '/vpt',
    '/vinclub',
    '/owner-vinpearl',
    '/villaowner-vinpearl',
    '/cloudhms',
    '/api/mobile-vinpearl',
    '/mobile-vinpearl/v2',
    '/mobile-vinpearl/v3',
    '/mobile-vinpearl-v2'
]

def test_bp(bp):
    u = f"https://premium-api.product.cloudhms.io{bp}/booking/create"
    try:
        r = requests.post(u, json={'dummy': 1}, headers=h_hms, timeout=5)
        return bp, r.status_code, r.text[:120]
    except Exception as e:
        return bp, 0, str(e)

print(f'Testing {len(base_paths)} base paths on premium-api.product.cloudhms.io...')
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(test_bp, base_paths))

for bp, code, text in sorted(results, key=lambda x: x[0]):
    if code != 404:
        print(f'🔥 [{bp}] -> HTTP {code} | {text}')
    else:
        print(f'   [{bp}] -> HTTP {code}')
