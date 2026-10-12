import zipfile, struct

manifest = zipfile.ZipFile('myvinpearl_base.apk').read('AndroidManifest.xml')
str_count = struct.unpack('<I', manifest[16:20])[0]
strings = []
off = 36
for i in range(str_count):
    s_off = 36 + str_count*4 + struct.unpack('<I', manifest[off+i*4:off+(i+1)*4])[0]
    u16_len = struct.unpack('<H', manifest[s_off:s_off+2])[0]
    s = manifest[s_off+2:s_off+2+u16_len*2].decode('utf-16le', errors='ignore')
    strings.append(s)

# find all strings that look like schemes, hosts, paths or actions
print("Relevant manifest strings:")
for s in strings:
    if any(k in s for k in ['booking', 'hotel', 'checkout', 'cart', 'deep', 'link', 'scheme', 'http']):
        print(" ", s)
