import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes4.dex')

string_ids_size, string_ids_off = struct.unpack_from('<II', data, 0x38)
type_ids_size, type_ids_off = struct.unpack_from('<II', data, 0x40)
method_ids_size, method_ids_off = struct.unpack_from('<II', data, 0x58)
class_defs_size, class_defs_off = struct.unpack_from('<II', data, 0x60)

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

def read_uleb128(data, pos):
    result = 0
    shift = 0
    while True:
        b = data[pos]
        pos += 1
        result |= (b & 0x7f) << shift
        if not (b & 0x80): break
        shift += 7
    return result, pos

for i in range(class_defs_size):
    class_idx, access_flags, super_idx, int_off, src_idx, ann_off, class_data_off, static_val_off = struct.unpack_from('<IIIIIIII', data, class_defs_off + i * 32)
    cname = get_type(class_idx)
    if cname == 'Lnet/cloudhms/hmscore/viewmodel/booking/HotelViewModel;':
        pos = class_data_off
        static_fields, pos = read_uleb128(data, pos)
        instance_fields, pos = read_uleb128(data, pos)
        direct_methods, pos = read_uleb128(data, pos)
        virtual_methods, pos = read_uleb128(data, pos)
        for _ in range(static_fields + instance_fields):
            _, pos = read_uleb128(data, pos); _, pos = read_uleb128(data, pos)
        mid = 0
        for _ in range(direct_methods):
            mid_d, pos = read_uleb128(data, pos); mid += mid_d
            _, pos = read_uleb128(data, pos); code_off, pos = read_uleb128(data, pos)
            class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
            if 'signature' in get_str(name_idx).lower():
                print(f'Direct {get_str(name_idx)}: code_off={hex(code_off)}')
        mid = 0
        for _ in range(virtual_methods):
            mid_d, pos = read_uleb128(data, pos); mid += mid_d
            _, pos = read_uleb128(data, pos); code_off, pos = read_uleb128(data, pos)
            class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
            if 'signature' in get_str(name_idx).lower():
                print(f'Virtual {get_str(name_idx)}: code_off={hex(code_off)}')
                registers_size, ins_size, outs_size, tries_size, debug_info_off, insns_size = struct.unpack_from('<HHHHII', data, code_off)
                insns = data[code_off+16:code_off+16+insns_size*2]
                print(f'  insns_size={insns_size}')
                for ipos in range(0, len(insns)-3, 2):
                    op = insns[ipos]
                    if op in [0x1a, 0x1b]:
                        sidx, = struct.unpack_from('<H', insns, ipos+2)
                        print(f'    const-string: "{get_str(sidx)}"')
                    elif op in [0x6e, 0x6f, 0x70, 0x71, 0x72, 0x74, 0x75, 0x76, 0x77, 0x78]:
                        inv_mid, = struct.unpack_from('<H', insns, ipos+2)
                        if inv_mid < method_ids_size:
                            iclass_idx, iproto_idx, iname_idx = struct.unpack_from('<HHI', data, method_ids_off + inv_mid * 8)
                            print(f'    invoke: {get_type(iclass_idx)}->{get_str(iname_idx)}')
