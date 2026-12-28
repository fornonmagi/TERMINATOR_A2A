import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.exceptions import InvalidSignatureError

# Generate a temporary RSA-3072 key pair in memory
key = rsa.generate_private_key(
    public_exponent=65537,
    key_size=3072
)

# Sign a test token
payload = {"sub": "phase0-test-agent"}
token = jwt.encode(payload, key, algorithm="RS256")

# Verify the original token
verified = jwt.decode(
    token,
    key.public_key(),
    algorithms=["RS256"]
)

assert verified == payload
print("PASS: Original token verified")

# Alter one character in the signature
parts = token.split(".")
altered_signature = (
    "A" if parts[2][0] != "A" else "B"
) + parts[2][1:]

altered_token = parts[0] + "." + parts[1] + "." + altered_signature

# Confirm the altered token is rejected
try:
    jwt.decode(
        altered_token,
        key.public_key(),
        algorithms=["RS256"]
    )
    raise AssertionError("Tampered token was accepted")
except InvalidSignatureError:
    print("PASS: Altered signature rejected")

print("PASS: RS256 tamper-resistance test")