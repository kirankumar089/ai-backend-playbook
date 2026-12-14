"""Calculate a small model's weight storage and show why it is only a floor."""

PARAMETERS = 3_000_000_000
BYTES_PER_WEIGHT = 0.5  # idealised 4-bit weight only; metadata excluded
GB = 1_000_000_000


def main():
    weight_bytes = PARAMETERS * BYTES_PER_WEIGHT
    print("Toy estimate: 3,000,000,000 parameters at 4 bits each")
    print(f"Weight-only floor: {weight_bytes / GB:.2f} GB")
    print("This is not a full runtime budget: metadata, cache and runtime need room.")


if __name__ == "__main__":
    main()
