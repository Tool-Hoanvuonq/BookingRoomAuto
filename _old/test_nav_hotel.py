import requests, time, re

def exec_shell(cmd):
    r = requests.post('http://127.0.0.1:8765/execute', json={'action': 'shell', 'type': 'shell', 'command': cmd}, timeout=15)
    return r.json().get('result', {}).get('output', '')

print("[*] Tapping Khach san (cvHotel)...")
# Let's find bounds of cvHotel in /sdcard/ui.xml
xml = exec_shell("cat /sdcard/ui.xml")
m = re.search(r'resource-id="net\.cloudhms\.booking\.vinpearl:id/cvHotel"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"', xml)
if m:
    x1, y1, x2, y2 = map(int, m.groups())
    cx = (x1 + x2) // 2
    cy = (y1 + y2) // 2
    print(f"[*] Found cvHotel at center ({cx}, {cy})")
    exec_shell(f"input tap {cx} {cy}")
    time.sleep(2)
    exec_shell("uiautomator dump /sdcard/ui.xml")
    xml2 = exec_shell("cat /sdcard/ui.xml")
    texts = re.findall(r'text="([^"]+)"', xml2)
    print("[*] Screen after tap:")
    for t in texts:
        print("  ->", t.encode('utf-8', errors='replace').decode('utf-8'))
else:
    print("[!] cvHotel not found in ui.xml")
