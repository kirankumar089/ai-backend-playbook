"""Write a small, reproducible environment report for the learner's notes."""
import platform
import sys
from pathlib import Path


def main():
    in_venv = sys.prefix != sys.base_prefix
    lines = [
        "Environment report",
        f"Python: {platform.python_version()}",
        f"Implementation: {platform.python_implementation()}",
        f"Virtual environment active: {in_venv}",
        f"Operating system: {platform.system()}",
        "Course pin: Python 3.13",
        "Recreate packages with: python -m pip install -r requirements/phase1.txt",
    ]
    destination = Path.cwd() / "setup_env_report.txt"
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines))
    print("Wrote setup_env_report.txt")


if __name__ == "__main__":
    main()
