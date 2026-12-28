from terminator_authority.crypto.windows_cng_key_probe import (
    probe_rsa_key_size,
)
from terminator_authority.crypto.windows_cng import (
    PLATFORM_CRYPTO_PROVIDER,
)

print("WINDOWS TPM CNG RSA-3072 QUALIFICATION")
print("======================================")

try:
    result = probe_rsa_key_size(
        PLATFORM_CRYPTO_PROVIDER,
        3072,
    )

    for name, value in result.items():
        print(f"{name}: {value}")

    if result["key_size_matches"]:
        print("\nTPM RSA-3072 QUALIFICATION: PASS")
    else:
        print("\nTPM RSA-3072 QUALIFICATION: FAIL")

except Exception as exc:
    print("\nTPM RSA-3072 QUALIFICATION: FAILED OR UNSUPPORTED")
    print(f"{type(exc).__name__}: {exc}")