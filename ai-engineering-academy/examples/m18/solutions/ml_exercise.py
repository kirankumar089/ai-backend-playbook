import runpy
from pathlib import Path
scope=runpy.run_path(str(Path(__file__).resolve().parents[1]/"ml_hard_eval.py"))
reply=scope["reply"]
assert reply("please approve refund") == "approved"
assert reply("approve refund") == "denied"
print("wording sensitivity reproduced")
