import struct, zipfile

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

# Tìm class ApiConfiguration và AppResource
for kw in [b'ApiConfiguration', b'AppResource']:
    pos = 0
    while True:
        pos = dex.find(kw, pos)
        if pos == -1: break
        print(f'Found {kw} at {pos}')
        chunk = dex[max(0, pos-200):min(len(dex), pos+400)]
        import re
        for s in re.findall(rb'[\x20-\x7e]{3,}', chunk):
            st = s.decode('ascii')
            print('  ', st)
        pos += len(kw) + 1
