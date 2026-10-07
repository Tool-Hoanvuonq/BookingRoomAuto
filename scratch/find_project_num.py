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

    # search for string containing digits of project number or setCLOUD_PROJECT_NUMBER
    for sidx in range(string_ids_size):
        s = get_str(sidx)
        if s.isdigit() and len(s) in [11, 12, 13]:
            print(f'{dex_name}: potential project number string: {s}')
