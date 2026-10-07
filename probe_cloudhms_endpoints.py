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

base_url = 'https://premium-api.product.cloudhms.io/mobile-vinpearl'

h_hms = {
    'User-Agent': 'VinHMS/vinpearl_experience_android-5.4.7',
    'X-App-Platform': 'android',
    'X-Distribution-Channel': 'VE_ANDROID',
    'Authorization': f'bearer {acc}',
    'Vin3S-Authorization': f'https://vin3s.au.auth0.com/api/v2 bearer {vin3s}',
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8'
}

endpoints = [
    # Booking
    '/booking/create',
    '/booking/create-new',
    '/booking/create-v2',
    '/booking/create-instant',
    '/booking/create-booking',
    '/booking/create-reservation',
    '/booking/create-point',
    '/booking/create-with-point',
    '/booking/create-by-point',
    '/booking/create-exchange',
    '/booking/exchange-point',
    '/booking/hold-room',
    '/booking/lock-room',
    '/booking/reserve',
    '/booking/book',
    
    # Villa Owner
    '/villa-owner/booking/create',
    '/villa-owner/create-booking',
    '/villa-owner/booking',
    '/villa-owner/exchange-point',
    '/villa-owner/check-exchange-point',
    '/villa-owner/deduct-point',
    
    # VPT
    '/vpt/booking/create',
    '/vpt/user/check-exchange-point',
    '/vpt/user/exchange-point',
    '/vpt/payment/create',
    
    # Payment
    '/payment/create',
    '/payment/villa-point',
    '/payment/point'
]

def test_ep(ep):
    u = base_url + ep
    try:
        r_post = requests.post(u, json={'dummy': 1}, headers=h_hms, timeout=5)
        text = r_post.text
        return ep, r_post.status_code, text[:100]
    except Exception as e:
        return ep, 0, str(e)

print(f'Probing {len(endpoints)} endpoints...')
with ThreadPoolExecutor(max_workers=10) as ex:
    results = list(ex.map(test_ep, endpoints))

for ep, code, text in sorted(results, key=lambda x: x[0]):
    if code not in [404, 403]:
        print(f'🔥 [{ep}] -> HTTP {code} | {text}')
    else:
        print(f'   [{ep}] -> HTTP {code}')
