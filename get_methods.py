import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

method_ids_size = struct.unpack('<I', dex[88:92])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]

print(f'method_ids_size={method_ids_size}, off={method_ids_off}')

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_method_info(meth_id):
    if meth_id >= method_ids_size: return 'OUT_OF_BOUNDS'
    m_off = method_ids_off + meth_id * 8
    class_idx, proto_idx, name_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    c_name = get_type_str(class_idx)
    m_name = get_str(name_idx)
    return f'{c_name}->{m_name}'

for mid in [26107, 27199, 46958, 47701, 27201, 27190]:
    print(f'Method {mid}: {get_method_info(mid)}')
