"""Reference solution: run the synthetic audio/image pipeline."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "local_multimodal.py"), run_name="__main__")
