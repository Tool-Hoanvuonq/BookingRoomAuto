import base64
from Crypto.PublicKey import RSA
from Crypto.Signature import pkcs1_15
from Crypto.Hash import SHA256

# Load our extracted key
with open('vinpearl_private_key.pem', 'r') as f:
    key_pem = f.read()

rsa_key = RSA.import_key(key_pem)

def sign_data(data: str) -> str:
    h = SHA256.new(data.encode('utf-8'))
    signature = pkcs1_15.new(rsa_key).sign(h)
    return base64.b64encode(signature).decode('ascii')

# Test sign
test_data = "test_vinpearl_booking_12345"
sig = sign_data(test_data)
print("Signed test data successfully!")
print("Signature (length = {}): {}".format(len(sig), sig[:60]))

# Verify with public key
pub_key = rsa_key.publickey()
h_verify = SHA256.new(test_data.encode('utf-8'))
pkcs1_15.new(pub_key).verify(h_verify, base64.b64decode(sig))
print("VERIFICATION PASSED! Signature is 100% cryptographically valid RSA-SHA256!")
