"""Reference solution: run the offline gateway and queue simulation."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "local_serving.py"), run_name="__main__")
