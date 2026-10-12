import zipfile, struct

with zipfile.ZipFile('myvinpearl_base.apk') as z:
    dex = z.read('classes4.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
type_ids_size = struct.unpack('<I', dex[64:68])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]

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

target_class = 'Lnet/cloudhms/hmscore/viewmodel/booking/ConfirmBookingViewModel$createBooking$1;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target_class:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f):
            _, off = read_uleb128(dex, off); _, off = read_uleb128(dex, off)
        curr_m = 0
        for _ in range(d_m + v_m):
            m_delta, off = read_uleb128(dex, off)
            curr_m += m_delta
            _, off = read_uleb128(dex, off)
            code_off, off = read_uleb128(dex, off)
            m_name = get_meth_name(curr_m)
            if code_off > 0:
                insns_size = struct.unpack('<I', dex[code_off+12:code_off+16])[0]
                if insns_size > 500:
                    insns = dex[code_off+16:code_off+16+insns_size*2]
                    print(f'Method: {m_name} (size: {insns_size})')
                    for k in range(0, len(insns)-6, 2):
                        op = insns[k]
                        # check if string 'create_booking_' is referenced
                        if op in [0x1A, 0x1B]:
                            sid = struct.unpack('<H', insns[k+2:k+4])[0] if op == 0x1A else struct.unpack('<I', insns[k+2:k+6])[0]
                            s = get_str(sid)
                            if s == 'create_booking_':
                                print(f'Found create_booking_ at offset {k}')
                                for j in range(max(0, k-40), min(len(insns)-6, k+80), 2):
                                    op_j = insns[j]
                                    if op_j in [0x1A, 0x1B]:
                                        s_j_id = struct.unpack('<H', insns[j+2:j+4])[0] if op_j == 0x1A else struct.unpack('<I', insns[j+2:j+6])[0]
                                        print(f'  {j:04d}: const-string {repr(get_str(s_j_id))}')
                                    elif op_j in [0x6E, 0x6F, 0x70, 0x71, 0x72]:
                                        mid_j = struct.unpack('<H', insns[j+2:j+4])[0]
                                        print(f'  {j:04d}: invoke {get_meth_name(mid_j)}')
