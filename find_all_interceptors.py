import struct, zipfile, re

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    for name in z.namelist():
        if not name.endswith('.dex'): continue
        dex = z.read(name)
        # Tìm các chuỗi lớp Interceptor
        interceptors = set(re.findall(rb'L[A-Za-z0-9_/$]+Interceptor[A-Za-z0-9_/$]*;', dex))
        if interceptors:
            print(f'=== {name} ===')
            for inc in sorted(interceptors):
                if b'cloudhms' in inc or b'vinpearl' in inc:
                    print(' ', inc.decode())
