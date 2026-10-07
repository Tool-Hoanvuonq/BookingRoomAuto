import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')

for dex_name in apk.namelist():
    if not dex_name.endswith('.dex'): continue
    data = apk.read(dex_name)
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

    for mid in range(method_ids_size):
        class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
        cname = get_type(class_idx)
        mname = get_str(name_idx)
        if 'SignatureBtb' in cname and mname == '<init>':
            print(f'{dex_name} Method #{mid}: {cname}->{mname}')
