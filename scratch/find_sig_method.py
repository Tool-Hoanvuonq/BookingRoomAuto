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

# Search all code items to see which method contains offset 0x10c2b4
# In classes4.dex, let's look at methods
for mid in range(method_ids_size):
    class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
    cname = get_type(class_idx)
    mname = get_str(name_idx)
    # let's search if any method name has signature
    if 'signature' in mname.lower() or 'keysign' in mname.lower() or 'gensign' in mname.lower():
        print(f'Method #{mid}: {cname}->{mname}')
