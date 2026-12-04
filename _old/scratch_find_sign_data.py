import struct, zipfile

for dex_name in ['classes4.dex', 'classes2.dex', 'classes.dex', 'classes3.dex']:
    z = zipfile.ZipFile('myvinpearl_base.apk')
    dex = z.read(dex_name)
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

    for i in range(class_defs_size):
        c_off = class_defs_off + i * 32
        c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
        c_name = get_type_str(c_idx)
        if 'FunctionUtil' in c_name:
            print(f'[{dex_name}] Found class: {c_name}')
            data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
            if data_off == 0: continue
            off = data_off
            s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
            d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
            for _ in range(s_f + i_f):
                _, off = read_uleb128(dex, off); _, off = read_uleb128(dex, off)
            curr_m = 0
            for _ in range(d_m + v_m):
                m_delta, off = read_uleb128(dex, off); curr_m += m_delta
                _, off = read_uleb128(dex, off)
                code_off, off = read_uleb128(dex, off)
                m_name = get_meth_name(curr_m)
                if 'signData' in m_name:
                    print(f'  >>> FOUND METHOD: {m_name} (code_off={code_off})')
                    if code_off > 0:
                        insns_size = struct.unpack('<I', dex[code_off+12:code_off+16])[0]
                        insns = dex[code_off+16:code_off+16+insns_size*2]
                        print(f'      Method size: {insns_size}')
                        for k in range(0, len(insns)-4):
                            if insns[k] == 0x1A:
                                s_id = struct.unpack('<H', insns[k+2:k+4])[0]
                                s = get_str(s_id)
                                if s: print(f'        const-string: "{s}"')
                            elif insns[k] == 0x1B:
                                s_id = struct.unpack('<I', insns[k+2:k+6])[0]
                                s = get_str(s_id)
                                if s: print(f'        const-string/j: "{s}"')
                            elif insns[k] in (0x6E, 0x74, 0x70, 0x76):
                                mid = struct.unpack('<H', insns[k+2:k+4])[0]
                                print(f'        call: {get_meth_name(mid)}')
