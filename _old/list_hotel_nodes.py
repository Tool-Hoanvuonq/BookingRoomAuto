import requests, re

r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': 'cat /sdcard/ui.xml'}, timeout=15)
xml = r.json().get('result', {}).get('output', '')
for m in re.finditer(r'<node [^>]*bounds="\[\d+,\d+\]\[\d+,\d+\]"', xml):
    node = m.group(0)
    if 'net.cloudhms.booking.vinpearl:id/' in node:
        # extract id, text, bounds
        rid = re.search(r'resource-id="([^"]+)"', node).group(1)
        txt = re.search(r'text="([^"]*)"', node).group(1)
        b = re.search(r'bounds="([^"]+)"', node).group(1)
        print(f"{rid:<50} text='{txt}' bounds={b}")
