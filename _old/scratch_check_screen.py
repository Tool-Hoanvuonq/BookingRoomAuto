import sys
sys.stdout.reconfigure(encoding='utf-8')
import requests
import re

payload = {'type': 'shell', 'command': 'adb shell cat /sdcard/ui.xml'}
r = requests.post('http://127.0.0.1:8765/execute', json=payload, timeout=16)
out = r.json().get('result', {}).get('output', '')
texts = re.findall(r'text="([^"]+)"', out)
print("Screen texts:", [t for t in texts if t.strip()])
