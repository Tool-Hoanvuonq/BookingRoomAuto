import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes4.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
proto_ids_off = struct.unpack('<I', dex[72:76])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

# Tìm method <init> của BookingRequest
target_meth_ids = []
for i in range(method_ids_size):
    m_off = method_ids_off + i * 8
    c_idx, p_idx, name_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    c_name = get_type_str(c_idx)
    m_name = get_str(name_idx)
    if 'BookingRequest' in c_name and m_name == '<init>':
        # get proto
        p_off = proto_ids_off + p_idx * 12
        shorty_idx, ret_idx, params_off = struct.unpack('<III', dex[p_off:p_off+12])
        print(f'Found BookingRequest.<init> (id={i}): {get_str(shorty_idx)}')
        target_meth_ids.append(i)

# Tìm nơi invoke
import re
for mid in target_meth_ids:
    pat = rb'[\x70\x76].' + bytes([mid & 0xFF, (mid >> 8) & 0xFF])
    for m in re.finditer(pat, dex):
        print(f'Invoke at offset {m.start()}')
        chunk = dex[max(0, m.start()-200):min(len(dex), m.start()+100)]
        import re as r2
        print('Chunk:', r2.sub(rb'[^\x20-\x7e]', rb' ', chunk).decode('ascii', errors='ignore'))
