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

def read_uleb128(data, off):
    res = 0
    shift = 0
    while True:
        b = data[off]
        off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return res, off

class_data_off = 9362604
off = class_data_off
s_fields, off = read_uleb128(dex, off)
i_fields, off = read_uleb128(dex, off)
d_meth, off = read_uleb128(dex, off)
v_meth, off = read_uleb128(dex, off)

print(f'VERSION_NAME lambda: d_meth={d_meth}, v_meth={v_meth}')

# Skip fields
for _ in range(s_fields + i_fields):
    _, off = read_uleb128(dex, off)
    _, off = read_uleb128(dex, off)

# Direct methods
for _ in range(d_meth):
    _, off = read_uleb128(dex, off)
    _, off = read_uleb128(dex, off)
    code_off, off = read_uleb128(dex, off)
    print('Direct code_off:', code_off)

# Virtual methods (invoke() nằm ở đây)
for _ in range(v_meth):
    _, off = read_uleb128(dex, off)
    _, off = read_uleb128(dex, off)
    code_off, off = read_uleb128(dex, off)
    print('Virtual code_off:', code_off)
    if code_off > 0:
        insns_size = struct.unpack('<I', dex[code_off+12:code_off+16])[0]
        insns = dex[code_off+16:code_off+16+insns_size*2]
        print('  insns hex:', insns.hex())
        for k in range(0, len(insns)-3):
            if insns[k] == 0x1A:
                s_id = struct.unpack('<H', insns[k+2:k+4])[0]
                print('  const-string:', get_str(s_id))
            elif insns[k] == 0x1B:
                s_id = struct.unpack('<I', insns[k+2:k+6])[0]
                print('  const-string/jumbo:', get_str(s_id))
