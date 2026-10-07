import zipfile, struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes4.dex')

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
    def __init__(self, pos):
        self.p = pos
    def read_uleb(self):
        res = 0; shift = 0
        while True:
            b = data[self.p]; self.p += 1
            res |= (b & 0x7f) << shift
            if not (b & 0x80): break
            shift += 7
        return res

# Find class defs
for c_i in range(class_defs_size):
    c_off = class_defs_off + c_i * 32
    class_idx, access_flags, superclass_idx, interfaces_off, source_file_idx, annotations_off, class_data_off, static_values_off = struct.unpack('<8I', data[c_off:c_off+32])
    c_name = get_type_str(class_idx)
    if 'ConfirmBookingViewModel' in c_name:
        print(f"\n==================== CLASS: {c_name} ====================")
        if class_data_off == 0: continue
        
        r = Reader(class_data_off)
        num_static_fields = r.read_uleb()
        num_instance_fields = r.read_uleb()
        num_direct_methods = r.read_uleb()
        num_virtual_methods = r.read_uleb()
        
        print(f"Fields: static={num_static_fields}, instance={num_instance_fields} | Methods: direct={num_direct_methods}, virtual={num_virtual_methods}")
        
        # Skip fields
        f_idx = 0
        for _ in range(num_static_fields):
            f_idx += r.read_uleb(); r.read_uleb()
        f_idx = 0
        for _ in range(num_instance_fields):
            f_idx += r.read_uleb(); r.read_uleb()

        # Direct & Virtual methods
        m_idx = 0
        all_methods = []
        for _ in range(num_direct_methods + num_virtual_methods):
            m_idx += r.read_uleb()
            acc = r.read_uleb()
            code_off = r.read_uleb()
            all_methods.append((m_idx, acc, code_off))

        for mid, acc, code_off in all_methods:
            c_type, m_name, p_idx = get_method_info(mid)
            print(f"\n  --- METHOD: {m_name} (mid={mid}, code_off={code_off}) ---")
            if code_off > 0:
                reg_size, in_size, out_size, tries_size, debug_off, insns_size = struct.unpack('<HHHHII', data[code_off:code_off+16])
                insns = data[code_off+16 : code_off+16+insns_size*2]
                
                ip = 0
                while ip < len(insns):
                    op = insns[ip]
                    if op == 0x1a and ip + 4 <= len(insns):
                        s_id = struct.unpack('<H', insns[ip+2:ip+4])[0]
                        print(f"      [ip={ip//2}] const-string: '{get_str(s_id)}'")
                        ip += 4
                    elif op == 0x1b and ip + 6 <= len(insns):
                        s_id = struct.unpack('<I', insns[ip+2:ip+6])[0]
                        print(f"      [ip={ip//2}] const-string/jumbo: '{get_str(s_id)}'")
                        ip += 6
                    elif 0x6e <= op <= 0x72 and ip + 6 <= len(insns):
                        target_mid = struct.unpack('<H', insns[ip+2:ip+4])[0]
                        tc, tn, _ = get_method_info(target_mid)
                        print(f"      [ip={ip//2}] invoke: {tc}->{tn}()")
                        ip += 6
                    elif 0x74 <= op <= 0x78 and ip + 6 <= len(insns):
                        target_mid = struct.unpack('<H', insns[ip+2:ip+4])[0]
                        tc, tn, _ = get_method_info(target_mid)
                        print(f"      [ip={ip//2}] invoke/range: {tc}->{tn}()")
                        ip += 6
                    elif 0x52 <= op <= 0x6d and ip + 4 <= len(insns):
                        target_fid = struct.unpack('<H', insns[ip+2:ip+4])[0]
                        fc, fn, ft = get_field_info(target_fid)
                        print(f"      [ip={ip//2}] field-access: {fc}->{fn} ({ft})")
                        ip += 4
                    else:
                        ip += 2

