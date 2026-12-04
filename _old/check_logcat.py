import requests

cmd = "logcat -d | grep -iE 'cloudhms|integrity|okhttp' | tail -n 30"
r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': cmd},
    timeout=15
)
out = r.json().get('result', {}).get('output', '')
print('Logcat results:\n', out.encode('utf-8', errors='replace').decode('utf-8'))
