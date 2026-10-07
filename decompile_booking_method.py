import zipfile, re

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# Find offset of mobile-vinpearl/booking/create
pos = data.find(b'mobile-vinpearl/booking/create')
print("Position:", pos)

# Find strings before and after
chunk = data[max(0, pos-1000):min(len(data), pos+1500)]
strs = re.findall(rb'[\x20-\x7e]{3,}', chunk)
print("=== Surrounding strings in classes2.dex ===")
for s in strs:
    print(' ', s.decode(errors='ignore'))
