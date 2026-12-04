import requests, re

r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': 'cat /sdcard/ui.xml'}, timeout=15)
xml = r.json().get('result', {}).get('output', '')
# find node with location_name_tv and 3 lines before it
idx = xml.find('location_name_tv')
if idx != -1:
    print(xml[max(0, idx-600):idx+300])
