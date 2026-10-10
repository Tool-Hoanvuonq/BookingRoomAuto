import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes4.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
method_ids_off = struct.unpack('<I', dex[92:96])[0]
method_ids_size = struct.unpack('<I', dex[88:92])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_meth_name(m_id):
    if m_id >= method_ids_size: return ''
    m_off = method_ids_off + m_id * 8
    c_idx, _, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}'

code_off = 1096404
insns_size = 1865
insns = dex[code_off+16:code_off+16+insns_size*2]

i = 0
while i < len(insns)-4:
    op = insns[i]
    if op in [0x6E, 0x6F, 0x70, 0x71, 0x72]: # invoke
        m_id = struct.unpack('<H', insns[i+2:i+4])[0]
        m_name = get_meth_name(m_id)
        if any(k in m_name.lower() for k in ['repo', 'service', 'booking', 'villa', 'verify', 'create']):
            print(f'{i:04d}: {m_name}')
        i += 6
    else:
        i += 2
