import zipfile, struct, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# DEX Header
fmt = '<8sI20sIIIIIIIIIIIIIIIIIII'
magic, checksum, signature, file_size, header_size, endian_tag, link_size, link_off, map_off, string_ids_size, string_ids_off, type_ids_size, type_ids_off, proto_ids_size, proto_ids_off, field_ids_size, field_ids_off, method_ids_size, method_ids_off, class_defs_size, class_defs_off, data_size, data_off = struct.unpack(fmt, data[:112])

print(f'string_ids_size: {string_ids_size}, class_defs_size: {class_defs_size}')

def get_str(idx):
    if idx >= string_ids_size: return None
    str_off = struct.unpack('<I', data[string_ids_off + idx*4 : string_ids_off + (idx+1)*4])[0]
    p = str_off
    while data[p] & 0x80: p += 1
    p += 1
    end = data.find(b'\x00', p)
    return data[p:end].decode('utf-8', errors='ignore')

target_str = 'mobile-vinpearl/booking/create'
target_idx = None
for i in range(string_ids_size):
    s = get_str(i)
    if s == target_str:
        target_idx = i
        print(f"Found string '{s}' at string_id {i}")
        break

# Let's search class definitions
for c_i in range(class_defs_size):
    c_off = class_defs_off + c_i * 32
    class_idx, access_flags, superclass_idx, interfaces_off, source_file_idx, annotations_off, class_data_off, static_values_off = struct.unpack('<IIIIIIII', data[c_off:c_off+32])
    
    # Check type descriptor
    if class_idx < type_ids_size:
        type_str_idx = struct.unpack('<I', data[type_ids_off + class_idx*4 : type_ids_off + (class_idx+1)*4])[0]
        c_name = get_str(type_str_idx)
        if c_name and ('vinpearl' in c_name.lower() or 'booking' in c_name.lower() or 'service' in c_name.lower() or 'api' in c_name.lower()):
            # check if this class annotations or methods mention booking
            if annotations_off > 0 and target_idx is not None:
                # search for target_idx in annotation buffer
                ann_chunk = data[annotations_off:annotations_off+2000]
                if struct.pack('<I', target_idx) in ann_chunk or struct.pack('<H', target_idx) in ann_chunk:
                    print(f"🎯 MATCH CLASS: {c_name} (class_idx={class_idx}, ann_off={annotations_off})")
