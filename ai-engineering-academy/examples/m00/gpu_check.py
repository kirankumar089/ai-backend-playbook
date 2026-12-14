"""
Module 0 - does PyTorch see your GPU, and is the GPU actually faster?   Needs: pip install torch (see the lesson for the right one).

Everything here runs on a machine with no NVIDIA GPU too: it says so and uses the CPU, which is how this file was tested on a Mac.
On your laptop the CUDA lines appear.
"""
import time

import torch


def pick_device():
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():            # Apple silicon: the same idea, a different backend
        return torch.device("mps")
    return torch.device("cpu")


def sync(device):
    """GPU calls return immediately and run later. Without waiting, a timer measures only the time to QUEUE the work."""
    if device.type == "cuda":
        torch.cuda.synchronize()
    elif device.type == "mps":
        torch.mps.synchronize()


def time_matmul(device, n, repeats=5):
    a = torch.randn(n, n, device=device)
    b = torch.randn(n, n, device=device)
    (a @ b)                                          # warm-up: the first call pays one-off start-up costs
    sync(device)
    start = time.perf_counter()
    for _ in range(repeats):
        c = a @ b
    sync(device)
    seconds = (time.perf_counter() - start) / repeats
    flops = 2 * n ** 3                               # n*n outputs, each a dot product of n multiplies and n adds
    return seconds, flops / seconds / 1e9


def main():
    print("torch", torch.__version__)
    print("cuda available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        p = torch.cuda.get_device_properties(0)
        free, total = torch.cuda.mem_get_info()
        print(f"gpu: {p.name} | compute capability {p.major}.{p.minor} | {total / 1e9:.2f} GB total, {free / 1e9:.2f} GB free right now")
        print("torch built for CUDA:", torch.version.cuda)
    device = pick_device()
    print("using device:", device)

    print(f"\n{'size':>6}{'cpu ms':>10}{'cpu GFLOP/s':>14}", end="")
    print(f"{device.type + ' ms':>10}{device.type + ' GFLOP/s':>14}{'speed-up':>10}" if device.type != "cpu" else "")
    for n in (256, 1024, 2048):
        cs, cg = time_matmul(torch.device("cpu"), n)
        line = f"{n:>6}{cs * 1000:>10.2f}{cg:>14.1f}"
        if device.type != "cpu":
            gs, gg = time_matmul(device, n)
            line += f"{gs * 1000:>10.2f}{gg:>14.1f}{cs / gs:>9.1f}x"
        print(line)

    x = torch.randn(1000, 1000)
    print("\ntensor lives on:", x.device, "| moving it:", x.to(device).device)
    if device.type == "cpu":
        print("(no GPU backend here, so there is nothing to move it to)")
    try:
        a, b = torch.randn(3, 3), torch.randn(3, 3, device=device)
        if device.type != "cpu":
            a + b
    except RuntimeError as e:
        print("mixing devices:", str(e).splitlines()[0][:110])


if __name__ == "__main__":
    main()
