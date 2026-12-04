import struct, zipfile

with zipfile.ZipFile('myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
type_ids_size = struct.unpack('<I', dex[64:68])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    if type_id >= type_ids_size: return ''
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_meth_name(m_id):
    if m_id >= method_ids_size: return ''
    m_off = method_ids_off + m_id * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}'

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

ann_off = 9756900
class_ann_off, fields_size, methods_size, params_size = struct.unpack('<IIII', dex[ann_off:ann_off+16])
off = ann_off + 16 + fields_size * 8
for i in range(methods_size):
    m_idx, m_ann_off = struct.unpack('<II', dex[off:off+8])
    off += 8
    name = get_meth_name(m_idx)
    # read annotations
    ann_set_size = struct.unpack('<I', dex[m_ann_off:m_ann_off+4])[0]
    http_method = ''
    http_path = ''
    for j in range(ann_set_size):
        item_off = struct.unpack('<I', dex[m_ann_off+4+j*4 : m_ann_off+8+j*4])[0]
        type_idx, e_off = read_uleb128(dex, item_off+1)
        ann_type = get_type_str(type_idx)
        if 'retrofit2/http' in ann_type:
            http_method = ann_type.split('/')[-1].replace(';', '')
            size, e_off = read_uleb128(dex, e_off)
            for _ in range(size):
                name_idx, e_off = read_uleb128(dex, e_off)
                val_type = dex[e_off]; e_off += 1
                val_arg = val_type >> 5; val_type = val_type & 0x1F
                if val_type == 0x17:
                    s_bytes = dex[e_off:e_off+val_arg+1]
                    e_off += val_arg + 1
                    s_id = int.from_bytes(s_bytes, 'little')
                    http_path = get_str(s_id)
    if 'booking' in http_path.lower() or 'booking' in name.lower() or 'order' in http_path.lower() or 'payment' in http_path.lower():
        print(f'{name} -> {http_method} {http_path}')
