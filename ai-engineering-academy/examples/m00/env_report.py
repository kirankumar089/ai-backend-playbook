"""
Module 0 - what is this Python, and is it the one you meant?   Run it inside the environment you want to check.

Prints facts that explain most "it works on my machine" problems: which Python, whether a virtual environment is active,
the default text encoding, and the versions of the packages the course uses (or "not installed").
"""
import importlib.metadata as md
import locale
import os
import platform
import sys
from pathlib import Path

PACKAGES = ["numpy", "pandas", "matplotlib", "seaborn", "httpx", "jupyterlab", "pytest", "torch"]


def installed(name):
    try:
        return md.version(name)
    except md.PackageNotFoundError:
        return "not installed"


def main():
    in_venv = sys.prefix != sys.base_prefix                       # inside a venv, prefix points at the venv, base_prefix at the real install
    print(f"python            {platform.python_version()} ({platform.python_implementation()})")
    print(f"virtual env       {'active' if in_venv else 'NOT active (this is the system Python)'}")
    print(f"interpreter dir   a folder named '{Path(sys.executable).parent.name}'   (Windows: Scripts, macOS/Linux: bin)")
    print(f"platform          {platform.system()} {platform.machine()}")
    print(f"text encoding     default for open(): {locale.getencoding()}   utf8_mode={sys.flags.utf8_mode}")
    print(f"logical CPUs      {os.cpu_count()}")
    print("packages")
    for p in PACKAGES:
        print(f"  {p:<12} {installed(p)}")


if __name__ == "__main__":
    main()
