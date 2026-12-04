import requests
import json

with open(r'custom_booking_tool\data\session_tokens.json', 'r', encoding='utf-8') as f:
    tk = json.load(f)

access_token = tk['access_token']
vin3s_token = tk['vin3s_token']

py_code = f"""import requests
import json

headers = {{
    'Accept': 'application/json',
    'Content-Type': 'application/json; charset=UTF-8',
    'Authorization': 'bearer {access_token}',
    'Vin3S-Authorization': 'https://vin3s.au.auth0.com/api/v2 bearer {vin3s_token}',
    'User-Agent': 'VinHMS/vinpearl_experience_android-6.2.2 (Build 2011261968; Android 12; SM-A115F)',
    'X-App-Platform': 'android',
    'X-App-Version': '6.2.2',
    'X-Device-Model': 'SM-A115F',
    'X-OS-Version': '12'
}}
try:
    r = requests.post('https://premium-api.product.cloudhms.io/mobile-vinpearl/booking/create', headers=headers, json={{}}, timeout=10)
    print(f'STATUS: {{r.status_code}}')
    print(f'BODY: {{r.text}}')
except Exception as e:
    print(f'ERROR: {{e}}')
"""

# Push to Termux
import base64
b64 = base64.b64encode(py_code.encode()).decode()
cmd = f"echo '{b64}' | base64 -d > /data/data/com.termux/files/home/test_req.py && python /data/data/com.termux/files/home/test_req.py"

print("[*] Gui script sang Redfinger va chay...")
r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': cmd}, timeout=15)
res = r.json()
print("[*] Ket qua:")
print(res.get('result', {}).get('output', ''))
