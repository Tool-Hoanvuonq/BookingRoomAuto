import requests, time, re

r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': 'input tap 360 252 && sleep 1 && uiautomator dump /sdcard/ui.xml && cat /sdcard/ui.xml'},
    timeout=15
)
xml = r.json().get('result', {}).get('output', '')
texts = re.findall(r'text="([^"]+)"', xml)
print("Texts after tapping tvPaymentType:")
for t in texts:
    print(" ->", t.encode('utf-8', errors='replace').decode('utf-8'))
