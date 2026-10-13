import requests
import re
import sys
import xml.etree.ElementTree as ET

# Set utf-8 output for windows console
sys.stdout.reconfigure(encoding='utf-8')

print("[*] Dang ket noi toi Redfinger de doc trang thai hien tai...")
r = requests.post('http://127.0.0.1:8765/execute', json={
    'action': 'shell',
    'type': 'shell',
    'command': 'cat /sdcard/ui.xml'
}, timeout=15)

out = r.json().get('result', {}).get('output', '')
print(f"[*] Do dai du lieu nhan duoc tu Redfinger: {len(out)} bytes")

if '<hierarchy' in out:
    root = ET.fromstring(out)
    elements = []
    for node in root.iter('node'):
        text = node.attrib.get('text', '').strip()
        res_id = node.attrib.get('resource-id', '').strip()
        bounds = node.attrib.get('bounds', '')
        if text:
            short_id = res_id.split('/')[-1] if '/' in res_id else res_id
            elements.append((text, short_id, bounds))
    
    print(f"[+] KET NOI THANH CONG! Tim thay {len(elements)} phan tu chu tren man hinh Phone:")
    for text, sid, bounds in elements:
        print(f"   -> '{text}' | id: {sid} | toado: {bounds}")
else:
    print("[!] Output raw:", out[:300])

