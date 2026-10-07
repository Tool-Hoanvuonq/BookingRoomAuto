import zipfile, struct, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

apk = zipfile.ZipFile('myvinpearl_base.apk')

for dex_name in [n for n in apk.namelist() if n.endswith('.dex')]:
    data = apk.read(dex_name)
    fmt = '<8sI20s20I'
    magic, checksum, sig, file_size, header_size, endian_tag, link_size, link_off, map_off, string_ids_size, string_ids_off, type_ids_size, type_ids_off, proto_ids_size, proto_ids_off, field_ids_size, field_ids_off, method_ids_size, method_ids_off, class_defs_size, class_defs_off, data_size, data_off = struct.unpack(fmt, data[:112])
    
    def get_str(idx):
        if idx >= string_ids_size: return ''
        off = struct.unpack('<I', data[string_ids_off + idx*4 : string_ids_off + (idx+1)*4])[0]
        p = off
        while data[p] & 0x80: p += 1
        p += 1
        end = data.find(b'\x00', p)
        return data[p:end].decode('utf-8', errors='ignore')

    def get_type_str(t_idx):
        if t_idx >= type_ids_size: return ''
        s_idx = struct.unpack('<I', data[type_ids_off + t_idx*4 : type_ids_off + (t_idx+1)*4])[0]
        return get_str(s_idx)

    target_idx = None
    for i in range(string_ids_size):
        if get_str(i) == 'mobile-vinpearl/booking/create':
            target_idx = i
            print(f'{dex_name}: target_str "mobile-vinpearl/booking/create" at string_idx {i}')
            break

    if target_idx is not None:
        # Search all class_defs for references
        for c_i in range(class_defs_size):
            c_off = class_defs_off + c_i * 32
            class_idx, access_flags, superclass_idx, interfaces_off, source_file_idx, annotations_off, class_data_off, static_values_off = struct.unpack('<8I', data[c_off:c_off+32])
            c_name = get_type_str(class_idx)
            
            # Check if annotations contain target_idx
            if annotations_off > 0:
                ann_data = data[annotations_off:annotations_off+8000]
                if struct.pack('<I', target_idx) in ann_data or struct.pack('<H', target_idx) in ann_data:
                    print(f"  --> FOUND in Class Annotation: {c_name}")
            
            # Check if class data (methods bytecode) contains target_idx
            if class_data_off > 0:
                cd_data = data[class_data_off:class_data_off+20000]
                if struct.pack('<I', target_idx) in cd_data or struct.pack('<H', target_idx) in cd_data:
                    print(f"  --> FOUND in Class Data: {c_name}")

