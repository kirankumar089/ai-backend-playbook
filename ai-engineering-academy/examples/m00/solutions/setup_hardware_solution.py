"""Compare the laptop's CPU and CUDA device report without claiming a benchmark."""
from pathlib import Path


def main():
    print("Record the actual CPU name and GPU fields from your own Windows run.")
    print("Do not compare timings from different devices as a universal ranking.")
    print("Use the report template in setup_hardware_report.txt.")
    Path("setup_hardware_report.txt").write_text(
        "CPU model: fill from your Windows system information\n"
        "GPU name: fill from nvidia-smi\n"
        "GPU memory total/free: fill from nvidia-smi\n"
        "CUDA compute capability: fill from the PyTorch CUDA check\n"
        "What did you measure, and what did you not measure?\n",
        encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
