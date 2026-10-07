import zipfile, re

apk = zipfile.ZipFile('myvinpearl_base.apk')
for dex_name in ['classes.dex', 'classes2.dex', 'classes3.dex', 'classes4.dex', 'classes5.dex']:
    data = apk.read(dex_name)
    pos = 0
    while True:
        idx = data.find(b'booking/create', pos)
        if idx == -1:
            break
        print(f"Found 'booking/create' at {idx} in {dex_name}")
        chunk = data[max(0, idx-200):min(len(data), idx+300)]
        strs = re.findall(rb'[\x20-\x7e]{3,}', chunk)
        print("  Strings:", [s.decode(errors='ignore') for s in strs])
        pos = idx + len(b'booking/create')
