import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
field_ids_off = struct.unpack('<I', dex[84:88])[0]
field_ids_size = struct.unpack('<I', dex[80:84])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_field_name(f_id):
    f_off = field_ids_off + f_id * 8
    _, _, name_idx = struct.unpack('<HHI', dex[f_off:f_off+8])
    return get_str(name_idx)

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

# Tìm BookingRequest class_def
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    c_name = get_type_str(c_idx)
    if c_name == 'Lnet/cloudhms/hmsbase/network/request/booking/BookingRequest;':
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_fields, off = read_uleb128(dex, off)
        i_fields, off = read_uleb128(dex, off)
        d_meth, off = read_uleb128(dex, off)
        v_meth, off = read_uleb128(dex, off)
        print(f'BookingRequest: s_fields={s_fields}, i_fields={i_fields}')
        f_idx = 0
        for _ in range(s_fields):
            diff, off = read_uleb128(dex, off); f_idx += diff
            flags, off = read_uleb128(dex, off)
            print(f'  static field: {get_field_name(f_idx)}')
        f_idx = 0
        for _ in range(i_fields):
            diff, off = read_uleb128(dex, off); f_idx += diff
            flags, off = read_uleb128(dex, off)
            print(f'  instance field: {get_field_name(f_idx)}')
        break
