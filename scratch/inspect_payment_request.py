import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

string_ids_size, string_ids_off = struct.unpack_from('<II', data, 0x38)
type_ids_size, type_ids_off = struct.unpack_from('<II', data, 0x40)
field_ids_size, field_ids_off = struct.unpack_from('<II', data, 0x50)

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

# Search fields in PaymentCreateRequest
for fid in range(field_ids_size):
    class_idx, type_idx, name_idx = struct.unpack_from('<HHI', data, field_ids_off + fid * 8)
    cname = get_type(class_idx)
    if 'PaymentCreateRequest' in cname:
        print(f'Field #{fid}: {cname}->{get_str(name_idx)} : {get_type(type_idx)}')
