import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
proto_ids_off = struct.unpack('<I', dex[76:80])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]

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

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

m_off = method_ids_off + 11370 * 8
c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
print("Signature:", get_proto_str(p_idx))

# find class def for FunctionUtil$Companion
target = 'Lnet/cloudhms/hmscore/utils/FunctionUtil$Companion;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f): read_uleb128(dex, off); read_uleb128(dex, off)
        
        curr_m = 0
        for _ in range(d_m):
            delta, off = read_uleb128(dex, off); curr_m += delta
            acc, off = read_uleb128(dex, off)
            code, off = read_uleb128(dex, off)
            if curr_m == 11370:
                print(f"Found code_off in direct: {code}")
        curr_m = 0
        for _ in range(v_m):
            delta, off = read_uleb128(dex, off); curr_m += delta
            acc, off = read_uleb128(dex, off)
            code, off = read_uleb128(dex, off)
            if curr_m == 11370:
                print(f"Found code_off in virtual: {code}")
                # disasm
                sz = struct.unpack('<I', dex[code+12:code+16])[0] * 2
                insns = dex[code+16:code+16+sz]
                k = 0
                while k < len(insns):
                    op = insns[k]
                    if op == 0x1A:
                        sid = struct.unpack('<H', insns[k+2:k+4])[0]
                        print(f"  [{k//2}] const-string v{insns[k+1]}, \"{get_str(sid)}\"")
                        k += 4
                    elif op in (0x6E, 0x74, 0x70, 0x76, 0x6F, 0x75, 0x71, 0x77):
                        cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                        c_off = method_ids_off + cmid * 8
                        cc_idx, cp_idx, cn_idx = struct.unpack('<HHI', dex[c_off:c_off+8])
                        print(f"  [{k//2}] invoke {get_type_str(cc_idx)}->{get_str(cn_idx)}")
                        k += 6
                    else:
                        k += 2
