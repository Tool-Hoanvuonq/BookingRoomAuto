import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
type_ids_size = struct.unpack('<I', dex[64:68])[0]
field_ids_off = struct.unpack('<I', dex[84:88])[0]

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

def get_field_name(f_id):
    f_off = field_ids_off + f_id * 8
    c_idx, t_idx, n_idx = struct.unpack('<HHI', dex[f_off:f_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}'

idx = 1098834
chunk = dex[idx:idx+140]
for k in range(0, len(chunk)-4, 2):
    op = chunk[k]
    if op in (0x6E, 0x74, 0x70, 0x76, 0x71, 0x77):
        mid = struct.unpack('<H', chunk[k+2:k+4])[0]
        print(f'k={k:03d} (off={idx+k}): invoke {get_meth_name(mid)}')
    elif op in (0x1A, 0x1B):
        sid = struct.unpack('<H', chunk[k+2:k+4])[0]
        print(f'k={k:03d} (off={idx+k}): str "{get_str(sid)}"')
    elif op in (0x52, 0x53, 0x54, 0x55, 0x59, 0x5A, 0x5B):
        fid = struct.unpack('<H', chunk[k+2:k+4])[0]
        print(f'k={k:03d} (off={idx+k}): ifield {get_field_name(fid)}')
