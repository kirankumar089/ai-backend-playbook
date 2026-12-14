"""
Module 0 - how a computer stores the numbers a model is made of.

Standard library only (struct). A float is three fields: a sign bit, an exponent, and a mantissa. The three formats below
differ only in how many bits they give the exponent (range) and the mantissa (precision).

    fp32  1 sign + 8 exponent + 23 mantissa = 32 bits     the default for scientific code
    fp16  1 sign + 5 exponent + 10 mantissa = 16 bits     fine precision, SMALL range
    bf16  1 sign + 8 exponent +  7 mantissa = 16 bits     fp32's range with coarse precision ("brain float")
"""
import struct

FORMATS = {"fp32": (8, 23), "fp16": (5, 10), "bf16": (8, 7)}


def fp32_bits(x):
    return struct.unpack(">I", struct.pack(">f", x))[0]


def bits_of(x, fmt):
    """The bit pattern of x in the given format, as an int."""
    if fmt == "fp32":
        return fp32_bits(x)
    if fmt == "fp16":
        return struct.unpack(">H", struct.pack(">e", x))[0]       # raises OverflowError beyond 65504
    b = fp32_bits(x)                                               # bf16 is the top 16 bits of fp32, rounded to nearest-even
    return ((b + 0x7FFF + ((b >> 16) & 1)) >> 16) & 0xFFFF


def value_of(bits, fmt):
    if fmt == "fp32":
        return struct.unpack(">f", struct.pack(">I", bits))[0]
    if fmt == "fp16":
        return struct.unpack(">e", struct.pack(">H", bits))[0]
    return struct.unpack(">f", struct.pack(">I", bits << 16))[0]


def split(bits, fmt):
    e, m = FORMATS[fmt]
    total = 1 + e + m
    s = format(bits, f"0{total}b")
    return f"{s[0]} {s[1:1 + e]} {s[1 + e:]}"


def main():
    x = 0.1
    print(f"the number {x} in each format (sign | exponent | mantissa):")
    for fmt in FORMATS:
        b = bits_of(x, fmt)
        v = value_of(b, fmt)
        print(f"  {fmt}  {split(b, fmt):<36} stored value {v!r:<22} error {abs(v - x):.2e}")

    print("\nrange and precision:")
    print(f"  {'':<5}{'bits':>5}{'largest finite':>26}{'gap just above 1.0':>24}")
    largest = {"fp32": value_of(0x7F7FFFFF, "fp32"), "fp16": value_of(0x7BFF, "fp16"), "bf16": value_of(0x7F7F, "bf16")}
    for fmt, (e, m) in FORMATS.items():
        print(f"  {fmt:<5}{1 + e + m:>5}{largest[fmt]:>26.6g}{2.0 ** -m:>24.4g}")

    print("\n70000 is a perfectly ordinary number, but:")
    try:
        bits_of(70000.0, "fp16")
    except OverflowError as err:
        print("  fp16 ->", f"OverflowError: {err}")
    print("  bf16 ->", value_of(bits_of(70000.0, "bf16"), "bf16"), "  (in range, but only about 3 significant digits survive)")
    print("  fp32 ->", value_of(bits_of(70000.0, "fp32"), "fp32"))

    print("\nadding 1 to a number, then storing it (the gap between neighbouring values grows with the number):")
    for big in (100.0, 1000.0, 2048.0):
        cells = []
        for fmt in ("fp32", "fp16", "bf16"):
            cells.append(f"{fmt} {value_of(bits_of(big + 1.0, fmt), fmt):g}")
        print(f"  {big:g} + 1 ->  " + "   ".join(cells))

    print("\nint8 and a first taste of quantisation: 5 weights squeezed into one byte each")
    weights = [0.82, -1.40, 0.05, 2.10, -0.33]
    scale = max(abs(w) for w in weights) / 127
    q = [round(w / scale) for w in weights]
    back = [qi * scale for qi in q]
    print("  scale = largest |w| / 127 =", round(scale, 5))
    print("  stored int8 values:", q)
    print("  recovered:         ", [round(b, 3) for b in back])
    print("  worst error:       ", round(max(abs(a - b) for a, b in zip(weights, back)), 4))


if __name__ == "__main__":
    main()
