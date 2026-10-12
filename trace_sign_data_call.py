import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]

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

target = 'Lnet/cloudhms/hmscore/viewmodel/booking/ConfirmBookingViewModel$createBooking$1;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f): read_uleb128(dex, off); read_uleb128(dex, off)
        for _ in range(d_m): read_uleb128(dex, off); read_uleb128(dex, off); read_uleb128(dex, off)
        for _ in range(v_m):
            read_uleb128(dex, off); read_uleb128(dex, off)
            code, off = read_uleb128(dex, off)
            if code > 0:
                sz = struct.unpack('<I', dex[code+12:code+16])[0] * 2
                insns = dex[code+16:code+16+sz]
                # find invoke 11370 (signData)
                sig_bytes = struct.pack('<H', 11370)
                idx = 0
                while True:
                    p = insns.find(sig_bytes, idx)
                    if p == -1: break
                    print(f"Found call to signData at unit {p//2} (offset {p})")
                    # print 30 instructions before
                    start_u = max(0, p//2 - 40)
                    end_u = min(len(insns)//2, p//2 + 20)
                    for k in range(start_u * 2, end_u * 2, 2):
                        op = insns[k]
                        if op == 0x1A:
                            sid = struct.unpack('<H', insns[k+2:k+4])[0]
                            print(f"  [{k//2}] const-string \"{get_str(sid)}\"")
                        elif op in (0x6E, 0x74, 0x70, 0x76, 0x6F, 0x75, 0x71, 0x77):
                            cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                            print(f"  [{k//2}] invoke {get_meth_name(cmid)}")
                    idx = p + 2
