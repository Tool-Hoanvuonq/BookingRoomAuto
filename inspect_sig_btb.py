import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
proto_ids_off = struct.unpack('<I', dex[76:80])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
field_ids_off = struct.unpack('<I', dex[84:88])[0]

def get_str(str_id):
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_proto_str(p_idx):
    p_off = proto_ids_off + p_idx * 12
    s_idx, r_idx, param_off = struct.unpack('<III', dex[p_off:p_off+12])
    ret_type = get_type_str(r_idx)
    params = []
    if param_off > 0:
        param_sz = struct.unpack('<I', dex[param_off:param_off+4])[0]
        for i in range(param_sz):
            t_idx = struct.unpack('<H', dex[param_off+4+i*2 : param_off+6+i*2])[0]
            params.append(get_type_str(t_idx))
    return f"({', '.join(params)}) -> {ret_type}"

# search SignatureBtb
target = 'Lnet/cloudhms/hmsbase/network/request/booking/SignatureBtb;'
for mid in range(struct.unpack('<I', dex[88:92])[0]):
    m_off = method_ids_off + mid * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    if get_type_str(c_idx) == target:
        print(f"{get_str(n_idx)}: {get_proto_str(p_idx)}")

# also check fields
for fid in range(struct.unpack('<I', dex[80:84])[0]):
    f_off = field_ids_off + fid * 8
    c_idx, t_idx, n_idx = struct.unpack('<HHI', dex[f_off:f_off+8])
    if get_type_str(c_idx) == target:
        print(f"  Field: {get_str(n_idx)}: {get_type_str(t_idx)}")
