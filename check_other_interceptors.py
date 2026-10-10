import zipfile, re

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

for name in [b'PropertyInterceptor', b'BaseUrlInterceptor', b'VptInterceptor', b'CurlInterceptor']:
    pos = 0
    print(f'=== {name.decode()} ===')
    while True:
        pos = dex.find(name, pos)
        if pos == -1: break
        chunk = dex[max(0, pos-100):min(len(dex), pos+300)]
        strings = re.findall(rb'[\x20-\x7e]{3,}', chunk)
        for s in strings:
            st = s.decode('ascii')
            if any(k in st for k in ['X-', 'header', 'addHeader', 'Header', 'Property', 'Version', 'Platform']):
                print(' ', st)
        pos += len(name) + 1
