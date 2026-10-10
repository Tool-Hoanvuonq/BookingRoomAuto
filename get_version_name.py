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

# Tìm chuỗi xung quanh ApiConfiguration
pos = 0
while True:
    pos = dex.find(b'VERSION_NAME', pos)
    if pos == -1: break
    chunk = dex[max(0, pos-100):min(len(dex), pos+200)]
    import re
    for s in re.findall(rb'[\x20-\x7e]{3,}', chunk):
        print(s.decode('ascii'))
    pos += len(b'VERSION_NAME') + 1
