"""
Module 0 - how much GPU memory does a tensor take, and what happens when you ask for too much?   CUDA only.

On a machine without a CUDA GPU this prints one line and stops, so it is safe to run anywhere.
"""
import torch


def main():
    if not torch.cuda.is_available():
        print("no CUDA GPU on this machine: nothing to probe. Run this on your RTX 4050 laptop.")
        return
    dev = torch.device("cuda")
    free, total = torch.cuda.mem_get_info()
    print(f"before: {free / 1e9:.2f} GB free of {total / 1e9:.2f} GB (Windows and your display already use some)")

    x = torch.empty(250_000_000, dtype=torch.float32, device=dev)             # 250 million floats x 4 bytes = 1.0 GB
    print(f"after a 1.0 GB tensor: allocated by PyTorch {torch.cuda.memory_allocated() / 1e9:.2f} GB, reserved {torch.cuda.memory_reserved() / 1e9:.2f} GB")
    del x
    torch.cuda.empty_cache()

    print("\nasking for more than the card has, on purpose:")
    try:
        torch.empty(int(total * 1.5 / 4), dtype=torch.float32, device=dev)
    except torch.cuda.OutOfMemoryError as e:
        print("  torch.cuda.OutOfMemoryError:", str(e).split(".")[0])
    print("peak allocated this run:", f"{torch.cuda.max_memory_allocated() / 1e9:.2f} GB")


if __name__ == "__main__":
    main()
