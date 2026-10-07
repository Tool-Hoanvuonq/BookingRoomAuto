import zipfile
import re

apk = zipfile.ZipFile('myvinpearl_base.apk')
data = apk.read('classes2.dex')

# Search for all strings ending in /mobile-vinpearl/...
endpoints = re.findall(rb'([a-zA-Z0-9_/.-]*mobile-vinpearl/[a-zA-Z0-9_/.-]+)', data)
print("=== ALL Mobile Vinpearl API Endpoints in App APK ===")
for ep in sorted(set(endpoints)):
    print(ep.decode('utf-8', errors='ignore'))
