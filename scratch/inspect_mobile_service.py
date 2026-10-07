import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

string_ids_size, string_ids_off = struct.unpack_from('<II', data, 0x38)
type_ids_size, type_ids_off = struct.unpack_from('<II', data, 0x40)
proto_ids_size, proto_ids_off = struct.unpack_from('<II', data, 0x48)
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

def get_proto(idx):
    shorty_idx, return_type_idx, params_off = struct.unpack_from('<III', data, proto_ids_off + idx * 12)
    ret_type = get_type(return_type_idx)
    params = []
    if params_off != 0:
        size, = struct.unpack_from('<I', data, params_off)
        for p in range(size):
            type_idx, = struct.unpack_from('<H', data, params_off + 4 + p * 2)
            params.append(get_type(type_idx))
    param_str = ', '.join(params)
    return f'({param_str}) -> {ret_type}'

for mid in [46178, 46185]:
    class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
    print(f'Method #{mid}: {get_type(class_idx)}->{get_str(name_idx)}')
    print('  Proto:', get_proto(proto_idx))
