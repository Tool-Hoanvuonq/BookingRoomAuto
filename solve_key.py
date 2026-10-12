import struct

with open('libnative-lib.so', 'rb') as f:
    elf = f.read()

# Section 22: addr=0x0265E0, off=0x0245E0
data_off = 0x0245E0
data_addr = 0x0265E0

masked_key_off = data_off + (0x0265E0 - data_addr)
masked_key = elf[masked_key_off : masked_key_off + 1624]

secret_mask_off = data_off + (0x026C38 - data_addr)
secret_mask = elf[secret_mask_off : secret_mask_off + 32]

print("SECRET_MASK bytes:", list(secret_mask[:16]))
print("MASKED_KEY length:", len(masked_key))
print("First 32 bytes of MASKED_KEY:", list(masked_key[:32]))

# Let's inspect the code of getDecryptedKey at 0xBE65
# shndx=14 (.text): addr=0x00BE20, off=0x00BE20
func_off = 0x00BE64 # Thumb function (val has bit 0 set: 0xBE65 -> 0xBE64)
func_bytes = elf[func_off : func_off + 240]
print("func_bytes length:", len(func_bytes))

# If SECRET_MASK is 1 byte, let's test XORing MASKED_KEY with SECRET_MASK[0]!
mask_byte = secret_mask[0]
print(f"Testing XOR with mask_byte = 0x{mask_byte:02X} ({mask_byte}):")
unmasked = bytes(b ^ mask_byte for b in masked_key)
print("Unmasked prefix (first 100 bytes):")
print(unmasked[:100])
