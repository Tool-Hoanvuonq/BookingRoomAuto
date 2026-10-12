import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
type_ids_size = struct.unpack('<I', dex[64:68])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
proto_ids_off = struct.unpack('<I', dex[72:76])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ""
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    if type_id >= type_ids_size: return ""
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

for i in range(method_ids_size):
    m_off = method_ids_off + i * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    c_name = get_type_str(c_idx)
    n_name = get_str(n_idx)
    if 'MobileRepository' in c_name and n_name == 'createBooking':
        p_off = proto_ids_off + p_idx * 12
        shorty_idx, ret_idx, params_off = struct.unpack('<III', dex[p_off:p_off+12])
        print(f'{c_name}->{n_name} ret={get_type_str(ret_idx)}')
        if params_off > 0:
            p_size = struct.unpack('<I', dex[params_off:params_off+4])[0]
            for p in range(p_size):
                tid = struct.unpack('<H', dex[params_off+4+p*2:params_off+6+p*2])[0]
                print(f'   param {p}: {get_type_str(tid)}')
