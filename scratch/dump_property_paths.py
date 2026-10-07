import zipfile, struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

fmt = '<8sI20s20I'
magic, checksum, sig, file_size, header_size, endian_tag, link_size, link_off, map_off, string_ids_size, string_ids_off, type_ids_size, type_ids_off, proto_ids_size, proto_ids_off, field_ids_size, field_ids_off, method_ids_size, method_ids_off, class_defs_size, class_defs_off, data_size, data_off = struct.unpack(fmt, data[:112])

def get_str(idx):
    if idx >= string_ids_size: return ''
    off = struct.unpack('<I', data[string_ids_off + idx*4 : string_ids_off + (idx+1)*4])[0]
    p = off
    while data[p] & 0x80: p += 1
    p += 1
    end = data.find(b'\x00', p)
    return data[p:end].decode('utf-8', errors='ignore')

def get_type_str(t_idx):
    if t_idx >= type_ids_size: return ''
    s_idx = struct.unpack('<I', data[type_ids_off + t_idx*4 : type_ids_off + (t_idx+1)*4])[0]
    return get_str(s_idx)

def get_method_info(m_idx):
    if m_idx >= method_ids_size: return '', '', ''
    m_off = method_ids_off + m_idx * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', data[m_off:m_off+8])
    return get_type_str(c_idx), get_str(n_idx), p_idx

# Look for <clinit> of ApiConfiguration
for c_i in range(class_defs_size):
    c_off = class_defs_off + c_i * 32
    class_idx, access_flags, superclass_idx, interfaces_off, source_file_idx, annotations_off, class_data_off, static_values_off = struct.unpack('<8I', data[c_off:c_off+32])
    c_name = get_type_str(class_idx)
    if c_name == 'Lnet/cloudhms/hmsbase/network/ApiConfiguration;':
        print(f"=== Found {c_name} ===")
        # Dump strings in class bytecode
        if class_data_off > 0:
            chunk = data[class_data_off:class_data_off+6000]
            for s_i in range(string_ids_size):
                if struct.pack('<H', s_i) in chunk or struct.pack('<I', s_i) in chunk:
                    s = get_str(s_i)
                    if '/' in s or 'mobile' in s or 'header' in s:
                        print(f"  String: {s}")

