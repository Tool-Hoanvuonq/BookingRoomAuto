import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes4.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]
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

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

target_class = 'Lnet/cloudhms/hmscore/viewmodel/booking/ConfirmBookingViewModel$createBooking$1;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target_class:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off)
        i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off)
        v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f):
            _, off = read_uleb128(dex, off)
            _, off = read_uleb128(dex, off)
        for _ in range(d_m + v_m):
            _, off = read_uleb128(dex, off)
            _, off = read_uleb128(dex, off)
            code_off, off = read_uleb128(dex, off)
            if code_off > 0:
                insns_size = struct.unpack('<I', dex[code_off+12:code_off+16])[0]
                insns = dex[code_off+16:code_off+16+insns_size*2]
                print(f'Method code_off {code_off}, insns_size {insns_size}')
                # Scan const-string
                for k in range(0, len(insns)-4):
                    if insns[k] == 0x1A:
                        s_id = struct.unpack('<H', insns[k+2:k+4])[0]
                        s = get_str(s_id)
                        if s: print(f'  const-string: "{s}"')
                    elif insns[k] == 0x1B:
                        s_id = struct.unpack('<I', insns[k+2:k+6])[0]
                        s = get_str(s_id)
                        if s: print(f'  const-string/jumbo: "{s}"')
        break
