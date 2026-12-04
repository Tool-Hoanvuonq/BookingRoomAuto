import requests, re

r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': 'cat /sdcard/ui.xml'},
    timeout=15
)
xml = r.json().get('result', {}).get('output', '')
texts = re.findall(r'text="([^"]+)"', xml)
res_ids = re.findall(r'resource-id="([^"]+)"', xml)
for t in texts:
    print("Text:", t.encode('utf-8', errors='replace').decode('utf-8'))
for r in sorted(set(res_ids)):
    print("Res:", r)
