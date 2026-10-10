import struct, zipfile

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes2.dex')

string_ids_off = struct.unpack('<I', dex[60:64])[0]
string_ids_size = struct.unpack('<I', dex[56:60])[0]

def get_str(str_id):
    if str_id >= string_ids_size: return ''
    off = struct.unpack('<I', dex[string_ids_off + str_id*4 : string_ids_off + (str_id+1)*4])[0]
    b = dex[off]
    length = b & 0x7F
    return dex[off + 1 : off + 1 + length].decode('utf-8', errors='ignore')

# Dump toàn bộ từ 3262720 đến 3263200
start = 3262720
end = 3263150
i = start
while i < end:
    op = dex[i]
    if op == 0x1A: # const-string
        reg = dex[i+1]
        str_id = struct.unpack('<H', dex[i+2:i+4])[0]
        s = get_str(str_id)
        print(f'{i:07d}: const-string v{reg}, "{s}"')
        i += 4
    elif op == 0x1B: # const-string/jumbo
        reg = dex[i+1]
        str_id = struct.unpack('<I', dex[i+2:i+6])[0]
        s = get_str(str_id)
        print(f'{i:07d}: const-string/jumbo v{reg}, "{s}"')
        i += 6
    elif op == 0x54: # iget-object
        print(f'{i:07d}: iget-object v{dex[i+1]&0xF}, v{dex[i+1]>>4}, field@{struct.unpack("<H", dex[i+2:i+4])[0]}')
        i += 4
    elif op == 0x6E: # invoke-virtual
        print(f'{i:07d}: invoke-virtual meth@{struct.unpack("<H", dex[i+2:i+4])[0]}')
        i += 6
    elif op == 0x71: # invoke-static
        print(f'{i:07d}: invoke-static meth@{struct.unpack("<H", dex[i+2:i+4])[0]}')
        i += 6
    else:
        i += 2
