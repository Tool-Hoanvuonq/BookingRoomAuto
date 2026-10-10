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

# Đọc bytecode quanh các offset này
offsets = {
    'VERSION_NAME$2': 9362604,
    'VERSION_CODE$2': 9362563,
    'REQUESTOR_ID$2': 9362440,
    'AppResource': 9065687
}

for name, off in offsets.items():
    print(f'=== {name} ===')
    chunk = dex[off:off+400]
    # Scan opcodes const-string
    for i in range(0, len(chunk)-4):
        op = chunk[i]
        if op == 0x1A:
            s_id = struct.unpack('<H', chunk[i+2:i+4])[0]
            s = get_str(s_id)
            if s: print(f'  const-string: "{s}"')
        elif op == 0x1B:
            s_id = struct.unpack('<I', chunk[i+2:i+6])[0]
            s = get_str(s_id)
            if s: print(f'  const-string/jumbo: "{s}"')
