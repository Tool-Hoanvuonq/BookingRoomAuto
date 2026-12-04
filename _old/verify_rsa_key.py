import base64
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.backends import default_backend

with open('libnative-lib.so', 'rb') as f:
    elf = f.read()

data_off = 0x0245E0
data_addr = 0x0265E0
masked_key_off = data_off + (0x0265E0 - data_addr)
masked_key = elf[masked_key_off : masked_key_off + 1624]

secret_mask_off = data_off + (0x026C38 - data_addr)
mask_byte = elf[secret_mask_off]

unmasked_b64 = bytes(b ^ mask_byte for b in masked_key).decode('ascii')
print("Unmasked Base64 Private Key length:", len(unmasked_b64))

# Let's format as PEM
pem_key = "-----BEGIN PRIVATE KEY-----\n"
for i in range(0, len(unmasked_b64), 64):
    pem_key += unmasked_b64[i:i+64] + "\n"
pem_key += "-----END PRIVATE KEY-----\n"

print("PEM Key:")
print(pem_key[:200])
print("...")
print(pem_key[-100:])

# Validate loading with cryptography / pycryptodome / rsa
from Crypto.PublicKey import RSA
key = RSA.import_key(pem_key)
print(f"\nSUCCESS! Valid RSA Private Key: {key.size_in_bits()} bits!")
print("Key public exponent:", key.e)

with open('vinpearl_private_key.pem', 'w') as f:
    f.write(pem_key)
print("Saved to vinpearl_private_key.pem")
