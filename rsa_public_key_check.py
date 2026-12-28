from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding

# Generate temporary RSA-3072 key pair in memory
private_key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=3072
)

public_key = private_key.public_key()

# Export ONLY the public key in PEM format
public_pem = public_key.public_bytes(
    encoding=serialization.Encoding.PEM,
    format=serialization.PublicFormat.SubjectPublicKeyInfo
)

print("PASS: Public key exported to PEM")

# Reload the public key from PEM
reloaded_public_key = serialization.load_pem_public_key(public_pem)

print("PASS: Public key reloaded from PEM")

# Sign a test message using the private key
message = b"TERMINATOR Phase 0 public key test"

signature = private_key.sign(
    message,
    padding.PKCS1v15(),
    hashes.SHA256()
)

# Verify using the reloaded public key
reloaded_public_key.verify(
    signature,
    message,
    padding.PKCS1v15(),
    hashes.SHA256()
)

print("PASS: Reloaded public key verified signature")
print("PASS: RSA-3072 public-key serialization test")
print("PRIVATE KEY WAS NEVER EXPORTED")