import zipfile, re

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# Search for VinpearlService interface methods
pos = data.find(b'Lnet/cloudhms/hmsbase/network/service/VinpearlService;')
print("VinpearlService at:", pos)

# Find all annotations / strings that look like method names in VinpearlService
methods = re.findall(rb'(?:POST|GET|PUT|DELETE)\(["\']([a-zA-Z0-9_./-]+)["\']\)', data)
print(f"Found {len(methods)} HTTP annotations in classes2.dex:")
for m in set(methods):
    print(" ", m.decode())
