import os
import subprocess
import sys
from pathlib import Path

adb_path = r"C:\LDPlayer\LDPlayer9\adb.exe"
cert_path = Path.home() / ".mitmproxy" / "mitmproxy-ca-cert.pem"

if not cert_path.exists():
    print(f"Error: {cert_path} does not exist!")
    sys.exit(1)

# Read cert with cryptography to get subject hash
from cryptography import x509
from cryptography.hazmat.backends import default_backend
import hashlib

with open(cert_path, "rb") as f:
    cert_data = f.read()

cert = x509.load_pem_x509_certificate(cert_data, default_backend())

# Calculate Android subject hash (old hash format = 8 hex chars from MD5 of canonical subject DER)
# OpenSSL subject_hash_old is: MD5 of subject DER, taking first 4 bytes in little-endian order
# In cryptography: cert.subject.public_bytes() gives DER
subject_der = cert.subject.public_bytes(default_backend())
md5_hash = hashlib.md5(subject_der).digest()
hash_old = "%02x%02x%02x%02x" % (md5_hash[3], md5_hash[2], md5_hash[1], md5_hash[0])

print(f"Certificate subject: {cert.subject}")
print(f"Android subject hash: {hash_old}")

out_filename = f"{hash_old}.0"
out_filepath = Path(__file__).parent / out_filename

with open(out_filepath, "wb") as f:
    f.write(cert_data)

print(f"Prepared system cert file: {out_filepath}")

def run_adb(args):
    cmd = [adb_path] + args
    print(f"Running: {' '.join(cmd)}")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout:
        print(f"  Stdout: {res.stdout.strip()}")
    if res.stderr:
        print(f"  Stderr: {res.stderr.strip()}")
    return res

run_adb(["root"])
run_adb(["remount"])
run_adb(["push", str(out_filepath), f"/system/etc/security/cacerts/{out_filename}"])
run_adb(["shell", f"chmod 644 /system/etc/security/cacerts/{out_filename}"])

# Verify
res = run_adb(["shell", f"ls -la /system/etc/security/cacerts/{out_filename}"])
if out_filename in res.stdout:
    print(f"\n🎉 SUCCESS! Certificate {out_filename} successfully installed into LDPlayer System Store!")
else:
    print("\nWarning: Could not verify cert file in /system/etc/security/cacerts/")
