import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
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

def get_meth_name(m_id):
    m_off = method_ids_off + m_id * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}'

def get_field_name(f_id):
    f_off = field_ids_off + f_id * 8
    c_idx, t_idx, n_idx = struct.unpack('<HHI', dex[f_off:f_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}:{get_type_str(t_idx)}'

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]

target = 'Lnet/cloudhms/hmscore/viewmodel/booking/ConfirmBookingViewModel$createBooking$1;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f + d_m): read_uleb128(dex, off); read_uleb128(dex, off)
        for _ in range(v_m):
            read_uleb128(dex, off); read_uleb128(dex, off)
            code, off = read_uleb128(dex, off)
            if code > 0:
                sz = struct.unpack('<I', dex[code+12:code+16])[0] * 2
                insns = dex[code+16:code+16+sz]
                sig_bytes = struct.pack('<H', 11370)
                p = 56360 # offset where 11370 is
                # let's scan backwards to find instructions properly
                # or disassemble from 56000
                k = 56150
                while k < 56450:
                    op = insns[k]
                    # handle different widths
                    if op in (0x6E, 0x74, 0x70, 0x76):
                        cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"[{k}] invoke {get_meth_name(cmid)}")
                        k += 6
                    elif op in (0x6F, 0x75, 0x71, 0x77):
                        cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"[{k}] invoke-range {get_meth_name(cmid)}")
                        k += 6
                    elif op in (0x52, 0x53, 0x54, 0x55, 0x60, 0x61, 0x62, 0x63, 0x67, 0x68, 0x69):
                        fid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"[{k}] field {get_field_name(fid)}")
                        k += 4
                    elif op == 0x1A:
                        sid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"[{k}] const-string \"{get_str(sid)}\"")
                        k += 4
                    elif op == 0x22:
                        tid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"[{k}] new-instance {get_type_str(tid)}")
                        k += 4
                    else:
                        k += 2
                break
