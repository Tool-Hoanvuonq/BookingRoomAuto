import requests
import re

url = "https://booking.vinpearl.com/static/js/main.6e0e2618.js"
js = requests.get(url, timeout=15).text

print("JS length:", len(js))
endpoints = re.findall(r'["\'](/api/[^"\']+)["\']', js)
print("Found API paths:", len(endpoints))
unique_paths = sorted(set(endpoints))
for p in unique_paths:
    if any(k in p for k in ['order', 'hotel', 'book', 'cart', 'checkout', 'owner', 'point']):
        print("  ", p)
