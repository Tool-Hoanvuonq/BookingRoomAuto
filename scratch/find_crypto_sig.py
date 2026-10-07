import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')

for dex_name in apk.namelist():
    if not dex_name.endswith('.dex'): continue
    data = apk.read(dex_name)
    string_ids_size, string_ids_off = struct.unpack_from('<II', data, 0x38)
    method_ids_size, method_ids_off = struct.unpack_from('<II', data, 0x58)

    def get_str(idx):
        off, = struct.unpack_from('<I', data, string_ids_off + idx * 4)
        pos = off
        while data[pos] & 0x80: pos += 1
        pos += 1
        end = data.find(b'\x00', pos)
        return data[pos:end].decode('utf-8', errors='ignore')

    for mid in range(method_ids_size):
        class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
        mname = get_str(name_idx)
        if 'sign' in mname.lower() and ('rsa' in mname.lower() or 'hmac' in mname.lower() or 'sha' in mname.lower() or 'data' in mname.lower()):
            print(f'{dex_name} Method #{mid}: {mname}')
