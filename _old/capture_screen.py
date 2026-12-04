import requests, base64

r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': 'screencap -p /sdcard/screen.png && base64 /sdcard/screen.png'},
    timeout=25
)
b64_data = r.json().get('result', {}).get('output', '').strip()
if b64_data:
    raw = base64.b64decode(b64_data)
    with open('current_redfinger_screen.png', 'wb') as f:
        f.write(raw)
    print("Screenshot saved to current_redfinger_screen.png ({} bytes)!".format(len(raw)))
else:
    print("Failed to capture screenshot:", r.json())
