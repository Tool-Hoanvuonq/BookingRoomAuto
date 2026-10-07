import sys
import io
import re
import requests

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

r = requests.get('https://booking.vinpearl.com', headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}, timeout=15)
print('Status:', r.status_code)
scripts = re.findall(r'src=["\']([^"\']+\.js[^"\']*)["\']', r.text)
print('Scripts count:', len(scripts))

endpoints_found = set()

for s in scripts:
    if not s.startswith('http'):
        s_url = 'https://booking.vinpearl.com' + ('/' if not s.startswith('/') else '') + s
    else:
        s_url = s
    try:
        js_text = requests.get(s_url, timeout=10).text
        # Search for endpoints like https://...cloudhms... or /booking/... or api...
        matches = re.findall(r'https?://[a-zA-Z0-9.-]+\.cloudhms\.io[a-zA-Z0-9_./-]*', js_text)
        for m in matches:
            endpoints_found.add(m)
        api_matches = re.findall(r'["\'](/api/[a-zA-Z0-9_./-]+)["\']', js_text)
        for m in api_matches:
            if 'booking' in m.lower():
                endpoints_found.add(m)
    except Exception as e:
        pass

print('\nEndpoints found in booking.vinpearl.com JS:')
for ep in sorted(endpoints_found):
    print(' ', ep)
