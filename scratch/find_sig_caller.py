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

# Search for invocations of SignatureBtb.<init> in classes4.dex
target_mid = 3979
target_bytes = struct.pack('<H', target_mid)
pos = 0
while True:
    pos = data.find(target_bytes, pos)
    if pos == -1: break
    if pos >= 2 and data[pos-2] in [0x6e, 0x70, 0x71, 0x72]:
        print(f'Invocation of SignatureBtb.<init> at {hex(pos-2)}')
        # Let's inspect surrounding bytecode
        snippet = data[max(0, pos-100):min(len(data), pos+100)]
        print('  Snippet:', snippet)
    pos += 1
