"""Reference solution: run the offline local-model and Ollama-shape demonstration."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "local_hf_ollama.py"), run_name="__main__")
