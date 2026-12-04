import requests

r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': 'cat /sdcard/ui.xml'},
    timeout=16
)
print("Response:", r.status_code, r.text)
