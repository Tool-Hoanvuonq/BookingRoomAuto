import requests, re

r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': 'cat /sdcard/ui.xml'}, timeout=15)
xml = r.json().get('result', {}).get('output', '')

for node in re.findall(r'<node [^>]*>', xml):
    if any(k in node for k in ['điểm', 'diem', 'point', 'Switch', 'switch', 'Check', 'check']):
        print(node)
