import struct, zipfile, re

with zipfile.ZipFile(r'C:\Tool\BookingTour\myvinpearl_base.apk', 'r') as z:
    dex = z.read('classes4.dex')

pos = dex.find(b'ConfirmBookingViewModel.kt')
if pos != -1:
    chunk = dex[max(0, pos-2000):min(len(dex), pos+5000)]
    for s in re.findall(rb'[\x20-\x7e]{4,}', chunk):
        st = s.decode('ascii')
        if any(k in st.lower() for k in ['booking', 'signature', 'captcha', 'create', 'distribution']):
            print(' ', st)
