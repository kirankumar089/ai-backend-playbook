"""Record local CUDA availability without fabricating a remote GPU result."""
import torch


def main():
    print("torch", torch.__version__)
    print("cuda available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        free, total = torch.cuda.mem_get_info()
        print("gpu:", p.name)
        print("compute capability:", f"{p.major}.{p.minor}")
        print(f"memory: {free / 1e9:.2f} GB free of {total / 1e9:.2f} GB")
    else:
        print("No CUDA result to record on this machine.")


if __name__ == "__main__":
    main()
