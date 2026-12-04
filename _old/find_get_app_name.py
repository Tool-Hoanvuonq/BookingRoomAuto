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

# Tìm method getAppName (meth_id = 26107)
# Trong classes2.dex, tìm code_item của getAppName
pos = 0
while True:
    pos = dex.find(b'getAppName', pos)
    if pos == -1: break
    print(f'Found getAppName at {pos}')
    chunk = dex[max(0, pos-200):min(len(dex), pos+400)]
    import re
    for s in re.findall(rb'[\x20-\x7e]{3,}', chunk):
        print('  ', s.decode('ascii'))
    pos += len(b'getAppName') + 1
