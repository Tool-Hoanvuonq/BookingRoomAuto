import requests

cmd = "unzip -p /data/app/~~12C_-opoA9eVbTId6f7CsQ==/net.cloudhms.booking.vinpearl-1fudY7Atew7-ZdrSWjNqiQ==/split_config.armeabi_v7a.apk lib/armeabi-v7a/libnative-lib.so | strings | grep -C 5 MASKED_KEY"
r = requests.post(
    'http://127.0.0.1:8765/execute',
    json={'action': 'shell', 'type': 'shell', 'command': cmd},
    timeout=15
)
print('MASKED_KEY context:', r.json())
