import struct, zipfile, re

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

# Tìm MobileService annotations
pos = 0
while True:
    pos = dex.find(b'Lnet/cloudhms/hmsbase/network/service/MobileService;', pos)
    if pos == -1: break
    print('MobileService at', pos)
    pos += 50

# Tìm các string URL xung quanh createBooking
for kw in [b'booking/create', b'createBooking']:
    pos = 0
    while True:
        pos = dex.find(kw, pos)
        if pos == -1: break
        chunk = dex[max(0, pos-150):min(len(dex), pos+200)]
        strings = re.findall(rb'[\x20-\x7e]{4,}', chunk)
        for s in strings:
            st = s.decode('ascii')
            if any(k in st for k in ['booking', 'mobile', 'create', 'order', 'cart']):
                print(f'[{kw.decode()}]: {st}')
        pos += len(kw) + 1
