import zipfile, struct

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# Search for class names containing Api or Service or Repository
import re
classes = re.findall(rb'Lnet/cloudhms/[a-zA-Z0-9_/]+(?:Api|Service|Repository);', data)
for c in sorted(set(classes)):
    print(c.decode())
