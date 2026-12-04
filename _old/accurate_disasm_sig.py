import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes4.dex')
method_ids_off = struct.unpack('<I', dex[92:96])[0]
string_ids_off = struct.unpack('<I', dex[60:64])[0]
type_ids_off = struct.unpack('<I', dex[68:72])[0]
field_ids_off = struct.unpack('<I', dex[84:88])[0]

def get_str(str_id):
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + (type_id+1)*4])[0]
    return get_str(desc_str_id)

def get_meth_name(m_id):
    m_off = method_ids_off + m_id * 8
    c_idx, p_idx, n_idx = struct.unpack('<HHI', dex[m_off:m_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}'

def get_field_name(f_id):
    f_off = field_ids_off + f_id * 8
    c_idx, t_idx, n_idx = struct.unpack('<HHI', dex[f_off:f_off+8])
    return f'{get_type_str(c_idx)}->{get_str(n_idx)}:{get_type_str(t_idx)}'

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

# Dalvik instruction length table (in 16-bit code units)
OP_LEN = {
    0x00: 1, 0x01: 1, 0x02: 2, 0x03: 3, 0x04: 1, 0x05: 2, 0x06: 3, 0x07: 1,
    0x08: 2, 0x09: 3, 0x0a: 1, 0x0b: 1, 0x0c: 1, 0x0d: 1, 0x0e: 1, 0x0f: 1,
    0x10: 1, 0x11: 1, 0x12: 1, 0x13: 2, 0x14: 3, 0x15: 2, 0x16: 2, 0x17: 3,
    0x18: 5, 0x19: 2, 0x1a: 2, 0x1b: 3, 0x1c: 2, 0x1d: 1, 0x1e: 1, 0x1f: 2,
    0x20: 2, 0x21: 1, 0x22: 2, 0x23: 2, 0x24: 3, 0x25: 2, 0x26: 3, 0x27: 1,
    0x28: 1, 0x29: 2, 0x2a: 3, 0x2b: 3, 0x2c: 3, 0x2d: 2, 0x2e: 2, 0x2f: 2,
    0x30: 2, 0x31: 2, 0x32: 2, 0x33: 2, 0x34: 2, 0x35: 2, 0x36: 2, 0x37: 2,
    0x38: 2, 0x39: 2, 0x3a: 2, 0x3b: 2, 0x3c: 2, 0x3d: 2, 0x3e: 1, 0x3f: 1,
    0x40: 1, 0x41: 1, 0x42: 1, 0x43: 1, 0x44: 2, 0x45: 2, 0x46: 2, 0x47: 2,
    0x48: 2, 0x49: 2, 0x4a: 2, 0x4b: 2, 0x4c: 2, 0x4d: 2, 0x4e: 2, 0x4f: 2,
    0x50: 2, 0x51: 2, 0x52: 2, 0x53: 2, 0x54: 2, 0x55: 2, 0x56: 2, 0x57: 2,
    0x58: 2, 0x59: 2, 0x5a: 2, 0x5b: 2, 0x5c: 2, 0x5d: 2, 0x5e: 2, 0x5f: 2,
    0x60: 2, 0x61: 2, 0x62: 2, 0x63: 2, 0x64: 2, 0x65: 2, 0x66: 2, 0x67: 2,
    0x68: 2, 0x69: 2, 0x6a: 2, 0x6b: 2, 0x6c: 2, 0x6d: 2, 0x6e: 3, 0x6f: 3,
    0x70: 3, 0x71: 3, 0x72: 3, 0x74: 3, 0x75: 3, 0x76: 3, 0x77: 3, 0x78: 3,
    0x7b: 3, 0x7c: 3, 0x7d: 3, 0x7e: 3, 0x7f: 3,
}

class_defs_size = struct.unpack('<I', dex[96:100])[0]
class_defs_off = struct.unpack('<I', dex[100:104])[0]
target = 'Lnet/cloudhms/hmscore/viewmodel/booking/ConfirmBookingViewModel$createBooking$1;'

for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target:
        data_off = struct.unpack('<I', dex[c_off+24:c_off+28])[0]
        off = data_off
        s_f, off = read_uleb128(dex, off); i_f, off = read_uleb128(dex, off)
        d_m, off = read_uleb128(dex, off); v_m, off = read_uleb128(dex, off)
        for _ in range(s_f + i_f + d_m): read_uleb128(dex, off); read_uleb128(dex, off)
        for _ in range(v_m):
            read_uleb128(dex, off); read_uleb128(dex, off)
            code, off = read_uleb128(dex, off)
            if code > 0:
                sz = struct.unpack('<I', dex[code+12:code+16])[0]
                insns = dex[code+16:code+16+sz*2]
                pc = 0
                instructions = []
                while pc < len(insns) // 2:
                    op = insns[pc*2]
                    length = OP_LEN.get(op, 1)
                    if pc + length > len(insns) // 2:
                        break
                    instructions.append((pc, op, insns[pc*2:(pc+length)*2]))
                    pc += length
                
                # now find where invoke 11370 is
                for idx, (ipc, op, raw) in enumerate(instructions):
                    if op in (0x6E, 0x74, 0x70, 0x76, 0x6F, 0x75, 0x71, 0x77):
                        mid = struct.unpack('<H', raw[2:4])[0]
                        if mid == 11370:
                            print(f"\nFOUND signData at pc={ipc}! Dumping preceding 25 instructions:")
                            for j in range(max(0, idx-25), idx+5):
                                jpc, jop, jraw = instructions[j]
                                if jop in (0x6E, 0x74, 0x70, 0x76, 0x6F, 0x75, 0x71, 0x77):
                                    cmid = struct.unpack('<H', jraw[2:4])[0]
                                    print(f"  [{jpc}] invoke {get_meth_name(cmid)}")
                                elif jop in (0x52, 0x53, 0x54, 0x55, 0x60, 0x61, 0x62, 0x63, 0x67, 0x68, 0x69):
                                    fid = struct.unpack('<H', jraw[2:4])[0]
                                    print(f"  [{jpc}] field {get_field_name(fid)}")
                                elif jop == 0x1A:
                                    sid = struct.unpack('<H', jraw[2:4])[0]
                                    print(f"  [{jpc}] const-string \"{get_str(sid)}\"")
                                elif jop == 0x22:
                                    tid = struct.unpack('<H', jraw[2:4])[0]
                                    print(f"  [{jpc}] new-instance {get_type_str(tid)}")
                                else:
                                    print(f"  [{jpc}] op 0x{jop:02x}")
