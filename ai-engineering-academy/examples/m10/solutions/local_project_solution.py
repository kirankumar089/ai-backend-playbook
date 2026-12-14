"""Reference solution: run the offline chatbot regression suite."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).resolve().parents[1] / "local_project_tests.py"), run_name="__main__")
