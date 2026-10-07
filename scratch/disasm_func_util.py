import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes4.dex')

string_ids_size, string_ids_off = struct.unpack_from('<II', data, 0x38)
type_ids_size, type_ids_off = struct.unpack_from('<II', data, 0x40)
method_ids_size, method_ids_off = struct.unpack_from('<II', data, 0x58)

def get_str(idx):
    if idx >= string_ids_size: return f'<str_{idx}>'
    off, = struct.unpack_from('<I', data, string_ids_off + idx * 4)
    pos = off
    while data[pos] & 0x80: pos += 1
    pos += 1
    end = data.find(b'\x00', pos)
    return data[pos:end].decode('utf-8', errors='ignore')

def get_type(idx):
    if idx >= type_ids_size: return f'<type_{idx}>'
    desc_idx, = struct.unpack_from('<I', data, type_ids_off + idx * 4)
    return get_str(desc_idx)

for name, code_off in [('a', 0xf998c), ('b', 0xf99a4), ('c', 0xf99bc), ('d', 0xf99d4), ('write_f92d4', 0xf92d4), ('read_f968c', 0xf968c), ('write_f98c0', 0xf98c0)]:
    registers_size, ins_size, outs_size, tries_size, debug_info_off, insns_size = struct.unpack_from('<HHHHII', data, code_off)
    insns = data[code_off+16:code_off+16+insns_size*2]
    print(f'=== {name}: registers={registers_size}, ins={ins_size}, insns_size={insns_size} ===')
    for ipos in range(0, len(insns)-3, 2):
        op = insns[ipos]
        if op in [0x1a, 0x1b]:
            sidx, = struct.unpack_from('<H', insns, ipos+2)
            print(f'  const-string: "{get_str(sidx)}"')
        elif op in [0x6e, 0x6f, 0x70, 0x71, 0x72, 0x74, 0x75, 0x76, 0x77, 0x78]:
            inv_mid, = struct.unpack_from('<H', insns, ipos+2)
            if inv_mid < method_ids_size:
                iclass_idx, iproto_idx, iname_idx = struct.unpack_from('<HHI', data, method_ids_off + inv_mid * 8)
                print(f'  invoke: {get_type(iclass_idx)}->{get_str(iname_idx)}')
