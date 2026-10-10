import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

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

def get_method_name(meth_id):
    m_off = method_ids_off + meth_id * 8
    _, _, name_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    return get_str(name_idx)

# Parser ULEB128
def read_uleb128(data, off):
    res = 0
    shift = 0
    while True:
        b = data[off]
        off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80):
            break
        shift += 7
    return res, off

class_data_off = 9065687 # AppResource
off = class_data_off
static_fields_size, off = read_uleb128(dex, off)
instance_fields_size, off = read_uleb128(dex, off)
direct_methods_size, off = read_uleb128(dex, off)
virtual_methods_size, off = read_uleb128(dex, off)

print(f'AppResource fields: s={static_fields_size}, i={instance_fields_size}, d_meth={direct_methods_size}, v_meth={virtual_methods_size}')

# Skip fields
for _ in range(static_fields_size + instance_fields_size):
    _, off = read_uleb128(dex, off)
    _, off = read_uleb128(dex, off)

# Direct methods
meth_idx = 0
for _ in range(direct_methods_size):
    diff, off = read_uleb128(dex, off)
    meth_idx += diff
    flags, off = read_uleb128(dex, off)
    code_off, off = read_uleb128(dex, off)
    print(f'Direct meth: {get_method_name(meth_idx)} @ code_off {code_off}')

# Virtual methods
meth_idx = 0
for _ in range(virtual_methods_size):
    diff, off = read_uleb128(dex, off)
    meth_idx += diff
    flags, off = read_uleb128(dex, off)
    code_off, off = read_uleb128(dex, off)
    m_name = get_method_name(meth_idx)
    print(f'Virtual meth: {m_name} @ code_off {code_off}')
    # Nếu là getAppName thì đọc code
    if m_name == 'getAppName' and code_off > 0:
        # code_item: registers_size (2), ins_size (2), outs_size (2), tries_size (2), debug_info_off (4), insns_size (4)
        insns_size = struct.unpack('<I', dex[code_off+12:code_off+16])[0]
        insns = dex[code_off+16:code_off+16+insns_size*2]
        print('  getAppName insns bytes:', insns.hex())
        # Tìm const-string
        for k in range(0, len(insns)-3):
            if insns[k] == 0x1A:
                s_id = struct.unpack('<H', insns[k+2:k+4])[0]
                print(f'  const-string: "{get_str(s_id)}"')
