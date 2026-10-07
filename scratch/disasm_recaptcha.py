import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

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

# Method #26902: getRecaptchaToken, Method #26905: init
for mid in [26901, 26902, 26904, 26905]:
    class_idx, proto_idx, name_idx = struct.unpack_from('<HHI', data, method_ids_off + mid * 8)
    print(f'Method #{mid}: {get_type(class_idx)}->{get_str(name_idx)}')

# Let's inspect getRecaptchaToken bytecode in RecaptchaHelper
# Search for class_data_off of RecaptchaHelper
# In classes2.dex
pos = 0
for i in range(class_ids_size := struct.unpack_from('<I', data, 0x60)[0]):
    class_idx, access_flags, super_idx, int_off, src_idx, ann_off, class_data_off, static_val_off = struct.unpack_from('<IIIIIIII', data, 0x60 + 4 + i * 32)
    if get_type(class_idx) == 'Lnet/cloudhms/hmsbase/helper/RecaptchaHelper;':
        print(f'RecaptchaHelper: class_data_off={hex(class_data_off)}')
