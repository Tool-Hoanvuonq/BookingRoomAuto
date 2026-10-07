import zipfile, re

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# Search for MobileService methods
idx = data.find(b'Lnet/cloudhms/hmsbase/network/service/MobileService;')
print("MobileService class at:", idx)

# Find all occurrences of MobileService or VinpearlService
for svc in [b'Lnet/cloudhms/hmsbase/network/service/MobileService;', b'Lnet/cloudhms/hmsbase/network/service/VinpearlService;']:
    pos = 0
    while True:
        pos = data.find(svc, pos)
        if pos == -1:
            break
        print(f"Occurrence of {svc.decode()} at {pos}")
        chunk = data[max(0, pos-300):min(len(data), pos+400)]
        strs = re.findall(rb'[\x20-\x7e]{3,}', chunk)
        print("  Strings:", [s.decode(errors='ignore') for s in strs])
        pos += len(svc)
