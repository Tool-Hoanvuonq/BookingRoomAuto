import requests
import re
from urllib.parse import urljoin

base_url = "https://booking.vinpearl.com"
r = requests.get(base_url, headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}, timeout=10)

scripts = re.findall(r'<script[^>]+src=["\']([^"\']+\.js)["\']', r.text)
print(f"Found {len(scripts)} scripts on {base_url}:")
for s in scripts:
    full_url = urljoin(base_url, s)
    print(" ", full_url)

# Scan the first few scripts for API base URLs or booking endpoints
for s in scripts[:8]:
    full_url = urljoin(base_url, s)
    try:
        js = requests.get(full_url, timeout=10).text
        apis = set(re.findall(r'https?://[a-zA-Z0-9\.\-]+(?:cloudhms|vinpearl)[a-zA-Z0-9\.\-/_]*', js))
        if apis:
            print(f"\n--- APIs found in {s.split('/')[-1]} ---")
            for api in sorted(apis):
                if any(k in api for k in ['booking', 'api', 'hms', 'payment', 'order', 'villa']):
                    print("  ", api)
    except Exception as e:
        pass
