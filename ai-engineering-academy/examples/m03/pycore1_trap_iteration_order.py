import os, subprocess, sys
for seed in ("1", "2", "3"): print(seed, subprocess.check_output([sys.executable, "-c", "print(list({'alpha','beta','gamma','delta'}))"], env={**os.environ, "PYTHONHASHSEED": seed}, text=True).strip())
print("dict insertion:", list(dict.fromkeys(("first", "second", "third"))))
