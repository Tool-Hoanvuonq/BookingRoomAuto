import requests, base64

cmd = "unzip -p /data/app/~~12C_-opoA9eVbTId6f7CsQ==/net.cloudhms.booking.vinpearl-1fudY7Atew7-ZdrSWjNqiQ==/split_config.armeabi_v7a.apk lib/armeabi-v7a/libnative-lib.so | base64"
r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': cmd},
    timeout=20
)
res = r.json().get('result', {}).get('output', '').strip()
if res:
    raw = base64.b64decode(res)
    with open('libnative-lib.so', 'wb') as f:
        f.write(raw)
    print(f"Successfully downloaded libnative-lib.so ({len(raw)} bytes)!")
else:
    print("Failed to download or empty output:", r.json())
