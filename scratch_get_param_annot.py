import struct, zipfile

dex = zipfile.ZipFile('myvinpearl_base.apk').read('classes2.dex')
string_ids_off = 112
string_ids_size = 51623
type_ids_off = 206604
type_ids_size = 9035
proto_ids_off = 242744
proto_ids_size = 14464
method_ids_off = 720864
method_ids_size = 64230
class_defs_off = 1234704
class_defs_size = 6839

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + str_id*4 + 4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

def get_type_str(type_id):
    if type_id >= type_ids_size: return ''
    desc_str_id = struct.unpack('<I', dex[type_ids_off + type_id*4 : type_ids_off + type_id*4 + 4])[0]
    return get_str(desc_str_id)

def read_uleb128(data, off):
    res = 0; shift = 0
    while True:
        b = data[off]; off += 1
        res |= (b & 0x7F) << shift
        if not (b & 0x80): break
        shift += 7
    return res, off

target_class = 'Lnet/cloudhms/hmsbase/network/service/MobileService;'
for i in range(class_defs_size):
    c_off = class_defs_off + i * 32
    c_idx = struct.unpack('<I', dex[c_off:c_off+4])[0]
    if get_type_str(c_idx) == target_class:
        ann_off = struct.unpack('<I', dex[c_off+20:c_off+24])[0]
        print(f'Found MobileService! annotations_off={ann_off}')
        if ann_off > 0:
            c_ann_off, f_size, m_size, p_size = struct.unpack('<IIII', dex[ann_off:ann_off+16])
            print(f'f_size={f_size}, m_size={m_size}, p_size={p_size}')
            
            # Find parameter annotations
            curr = ann_off + 16 + f_size * 8 + m_size * 8
            for pi in range(p_size):
                mid, p_ann_off = struct.unpack('<II', dex[curr:curr+8])
                curr += 8
                if mid == 46178: # MobileService.createBooking
                    print(f'Method createBooking parameter annotations_off={p_ann_off}')
                    list_size = struct.unpack('<I', dex[p_ann_off:p_ann_off+4])[0]
                    print(f'Parameter annotation list size: {list_size}')
                    for li in range(list_size):
                        ann_set_off = struct.unpack('<I', dex[p_ann_off+4+li*4:p_ann_off+8+li*4])[0]
                        print(f'Param {li} annotation_set_off={ann_set_off}')
                        if ann_set_off > 0:
                            num_ann = struct.unpack('<I', dex[ann_set_off:ann_set_off+4])[0]
                            for ai in range(num_ann):
                                a_item_off = struct.unpack('<I', dex[ann_set_off+4+ai*4:ann_set_off+8+ai*4])[0]
                                a_off = a_item_off + 1
                                type_idx, a_off = read_uleb128(dex, a_off)
                                size_elem, a_off = read_uleb128(dex, a_off)
                                print(f'   Annotation: {get_type_str(type_idx)} (elements={size_elem})')
                                for ei in range(size_elem):
                                    name_idx, a_off = read_uleb128(dex, a_off)
                                    val_tag = dex[a_off]; a_off += 1
                                    print(f'     element name={get_str(name_idx)}, val_tag=0x{val_tag:02x}')
                                    if val_tag == 0x17:
                                        val_s_id = struct.unpack('<H', dex[a_off:a_off+2])[0]
                                        print(f'     >>> STRING VALUE: "{get_str(val_s_id)}"')
                                        a_off += 2
            
            # Also find method annotations for createBooking
            curr = ann_off + 16 + f_size * 8
            for mi in range(m_size):
                mid, m_ann_off = struct.unpack('<II', dex[curr:curr+8])
                curr += 8
                if mid == 46178:
                    print(f'Method createBooking method_annotation_set_off={m_ann_off}')
                    if m_ann_off > 0:
                        num_ann = struct.unpack('<I', dex[m_ann_off:m_ann_off+4])[0]
                        for ai in range(num_ann):
                            a_item_off = struct.unpack('<I', dex[m_ann_off+4+ai*4:m_ann_off+8+ai*4])[0]
                            a_off = a_item_off + 1
                            type_idx, a_off = read_uleb128(dex, a_off)
                            size_elem, a_off = read_uleb128(dex, a_off)
                            print(f'   Method Annotation: {get_type_str(type_idx)} (elements={size_elem})')
                            for ei in range(size_elem):
                                name_idx, a_off = read_uleb128(dex, a_off)
                                val_tag = dex[a_off]; a_off += 1
                                if val_tag == 0x17:
                                    val_s_id = struct.unpack('<H', dex[a_off:a_off+2])[0]
                                    print(f'     >>> METHOD STRING VALUE ({get_str(name_idx)}): "{get_str(val_s_id)}"')
                                    a_off += 2
