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

def get_field_info(f_idx):
    if f_idx >= field_ids_size: return '', '', ''
    f_off = field_ids_off + f_idx * 8
    c_idx, t_idx, n_idx = struct.unpack('<HHI', data[f_off:f_off+8])
    return get_type_str(c_idx), get_str(n_idx), get_type_str(t_idx)

class Reader:
    def __init__(self, pos): self.p = pos
    def read_uleb(self):
        res = 0; shift = 0
        while True:
            b = data[self.p]; self.p += 1
            res |= (b & 0x7f) << shift
            if not (b & 0x80): break
            shift += 7
        return res

for c_i in range(class_defs_size):
    c_off = class_defs_off + c_i * 32
    class_idx, access_flags, superclass_idx, interfaces_off, source_file_idx, annotations_off, class_data_off, static_values_off = struct.unpack('<8I', data[c_off:c_off+32])
    c_name = get_type_str(class_idx)
    if 'AuthenticationInterceptor' in c_name or 'PropertyInterceptor' in c_name or 'VptInterceptor' in c_name:
        print(f'\n=== Interceptor: {c_name} ===')
        if class_data_off == 0: continue
        r = Reader(class_data_off)
        num_s = r.read_uleb(); num_i = r.read_uleb(); num_d = r.read_uleb(); num_v = r.read_uleb()
        for _ in range(num_s + num_i): r.read_uleb(); r.read_uleb()
        m_idx = 0
        for _ in range(num_d + num_v):
            m_idx += r.read_uleb(); acc = r.read_uleb(); code_off = r.read_uleb()
            c_type, m_name, p_idx = get_method_info(m_idx)
            if code_off > 0:
                print(f'  Method: {m_name}')
                reg_size, in_size, out_size, tries_size, debug_off, insns_size = struct.unpack('<HHHHII', data[code_off:code_off+16])
                insns = data[code_off+16 : code_off+16+insns_size*2]
                ip = 0
                while ip < len(insns):
                    op = insns[ip]
                    if op in [0x1a, 0x1b]:
                        s_id = struct.unpack('<H', insns[ip+2:ip+4])[0] if op == 0x1a else struct.unpack('<I', insns[ip+2:ip+6])[0]
                        s = get_str(s_id)
                        if len(s) > 1 and not s.startswith('\x08') and not s.startswith('\n'):
                            print(f'    const-string: \"{s}\"')
                        ip += 4 if op == 0x1a else 6
                    elif 0x6e <= op <= 0x72 and ip + 6 <= len(insns):
                        target_mid = struct.unpack('<H', insns[ip+2:ip+4])[0]
                        tc, tn, pi = get_method_info(target_mid)
                        if 'header' in tn.lower() or 'add' in tn.lower() or 'builder' in tc.lower():
                            print(f'    invoke: {tc}->{tn}()')
                        ip += 6
                    else:
                        ip += 2

