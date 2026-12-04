import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
string_ids_off = struct.unpack('<I', dex[60:64])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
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

methods = [
    (26889, "<clinit>", 3241856),
    (26890, "<init>", 3241896),
    (26891, "access$getStandardIntegrityManager$p", 3241388),
    (26892, "createActionHash", 3241760),
    (26893, "getCLOUD_PROJECT_NUMBER", 3241832),
    (26894, "init", 3241920),
    (26895, "requestIntegrityTokenWithHash", 3241412),
    (26896, "setCLOUD_PROJECT_NUMBER", 3241972),
]

for mid, name, code_off in methods:
    print(f'====================================')
    print(f'Method {mid}: {name} (code_off={code_off})')
    print(f'====================================')
    if code_off > 0:
        registers_size, ins_size, outs_size, tries_size, debug_info_off, insns_size = struct.unpack('<HHHHII', dex[code_off:code_off+16])
        print(f'regs: {registers_size}, ins: {ins_size}, outs: {outs_size}, insns_size: {insns_size}')
        insns = dex[code_off+16:code_off+16+insns_size*2]
        k = 0
        while k < len(insns):
            op = insns[k]
            if op == 0x1A: # const-string
                sid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] const-string v{insns[k+1]}, "{get_str(sid)}"')
                k += 4
            elif op == 0x1B: # const-string/jumbo
                sid = struct.unpack('<I', insns[k+2:k+6])[0]
                print(f'  [{k//2}] const-string/jumbo v{insns[k+1]}, "{get_str(sid)}"')
                k += 6
            elif op in (0x6E, 0x74, 0x70, 0x76): # invoke
                cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] invoke-{hex(op)} {get_meth_name(cmid)}')
                k += 6
            elif op in (0x6F, 0x75, 0x71, 0x77): # invoke/range
                cmid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] invoke-range-{hex(op)} {get_meth_name(cmid)}')
                k += 6
            elif op in (0x60, 0x61, 0x62, 0x63): # sget
                fid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] sget v{insns[k+1]}, {get_field_name(fid)}')
                k += 4
            elif op in (0x67, 0x68, 0x69): # sput
                fid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] sput v{insns[k+1]}, {get_field_name(fid)}')
                k += 4
            elif op in (0x52, 0x53, 0x54, 0x55): # iget
                fid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] iget v{insns[k+1]}, {get_field_name(fid)}')
                k += 4
            elif op in (0x59, 0x5A, 0x5B, 0x5C): # iput
                fid = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  [{k//2}] iput v{insns[k+1]}, {get_field_name(fid)}')
                k += 4
            elif op in (0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19):
                print(f'  [{k//2}] const-op {hex(op)}')
                k += 2
            else:
                k += 2
