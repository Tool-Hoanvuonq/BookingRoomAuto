import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
method_ids_off = struct.unpack('<I', dex[92:96])[0]
proto_ids_off = struct.unpack('<I', dex[72:76])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]

def get_str(str_id):
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + str_id*4 + 4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    off = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + type_id*4 + 4])[0]
    return get_str(off)

mid = 46178 # MobileService.createBooking
m_off = method_ids_off + mid * 8
c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
p_off = proto_ids_off + p_idx * 12
shorty_idx, ret_idx, params_off = struct.unpack('<III', dex[p_off:p_off+12])

print('Class:', get_type_str(c_idx))
print('Name:', get_str(n_idx))
print('Shorty:', get_str(shorty_idx))
print('Return:', get_type_str(ret_idx))
print('params_off:', params_off)
if params_off > 0:
    p_size = struct.unpack('<I', dex[params_off:params_off+4])[0]
    print('Num params:', p_size)
    for p in range(p_size):
        tid = struct.unpack('<H', dex[params_off+4+p*2 : params_off+6+p*2])[0]
        print(f'   param {p}: {get_type_str(tid)}')
