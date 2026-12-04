import struct, zipfile, re

z = zipfile.ZipFile('myvinpearl_base.apk')
dex = z.read('classes2.dex')

pos = dex.find(b'booking/create')
while pos != -1:
    chunk = dex[max(0, pos-200):min(len(dex), pos+400)]
    clean = re.sub(rb'[^\x20-\x7e]', rb' ', chunk).decode('ascii', errors='ignore')
    print('SNIP at', pos, ':', clean)
    pos = dex.find(b'booking/create', pos + 20)
