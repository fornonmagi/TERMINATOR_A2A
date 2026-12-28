import rfc8785

cases = [
    ("NaN", float("nan")),
    ("Positive infinity", float("inf")),
    ("Negative infinity", float("-inf")),
    ("Unsafe integer", 2**53),
    ("Unpaired Unicode surrogate", "\ud800"),
    ("Unsupported Python set", {1, 2}),
]

failed = []

print("Invalid-input rejection tests:")

for name, value in cases:
    try:
        rfc8785.dumps(value)
        failed.append(name)
        print(f"FAIL: {name} was accepted")
    except Exception as exc:
        print(f"PASS: {name} rejected as {type(exc).__name__}")

if failed:
    raise SystemExit("FAIL: Accepted invalid inputs: " + ", ".join(failed))

print("PASS: All invalid-input tests")