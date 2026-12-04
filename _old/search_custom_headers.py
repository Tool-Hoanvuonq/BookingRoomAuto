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

# Tìm string_id của các header
headers = ['X-Recaptcha-Token', 'X-Integrity-Token', 'X-API-Key', 'X-Device-Model']
target_ids = {}
for i in range(string_ids_size):
    s = get_str(i)
    if s in headers:
        target_ids[s] = i
        print(f'{s} -> string_id {i}')

import re
for name, s_id in target_ids.items():
    print(f'=== Searching uses of {name} ({s_id}) ===')
    # 0x1A reg s_id_low s_id_high
    pat = rb'[\x1A\x1B].' + bytes([s_id & 0xFF, (s_id >> 8) & 0xFF])
    for m in re.finditer(pat, dex):
        print(f'Found {name} at offset {m.start()}')
        snippet = dex[max(0, m.start()-100):min(len(dex), m.start()+300)]
        import re as r2
        print('Surround:', r2.sub(rb'[^\x20-\x7e]', rb' ', snippet).decode('ascii', errors='ignore'))
