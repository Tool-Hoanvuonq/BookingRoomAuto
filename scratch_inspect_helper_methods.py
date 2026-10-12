import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
class_defs_off = 1234704
class_defs_size = 6839
string_ids_off = 112
string_ids_size = 51623
type_ids_off = 206604
type_ids_size = 9035
method_ids_off = 720864
method_ids_size = 64230

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + str_id*4 + 4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    if type_id >= type_ids_size: return ''
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + type_id*4 + 4])[0]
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

target = 'Lnet/cloudhms/hmsbase/helper/PlayIntegrityHelper;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        print(f'PlayIntegrityHelper: static_fields={s_f}, instance_fields={i_f}, direct_methods={d_m}, virtual_methods={v_m}')
        for _ in range(s_f + i_f):
            _, off = read_uleb128(dex, off); _, off = read_uleb128(dex, off)
        curr_m = 0
        for mi in range(d_m + v_m):
            m_delta, off = read_uleb128(dex, off); curr_m += m_delta
            _, off = read_uleb128(dex, off)
            code_off, off = read_uleb128(dex, off)
            m_name = get_meth_name(curr_m)
            print(f'Method {mi}: {m_name} (code_off={code_off})')
