import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
field_ids_off = struct.unpack('<I', dex[84:88])[0]

def get_str(str_id):
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_meth_name(m_id):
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

# find signData method ID
for mid in range(struct.unpack('<I', dex[88:92])[0]):
    mname = get_meth_name(mid)
    if 'signData' in mname:
        print(f"signData method ID: {mid} -> {mname}")
        # find where it is implemented
        # search dex for instructions
