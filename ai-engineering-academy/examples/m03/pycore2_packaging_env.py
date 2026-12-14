"""
Module 3, lesson "Dependencies, packaging and project layout" - configuration
from environment variables, and the truth about .env files.

    python pycore2_packaging_env.py

Two claims, demonstrated:
  1. A variable exported in your shell IS visible via os.environ.
     (This capture run was started with MERIDIAN_MODE=dev in the environment,
      exactly as if you had typed `export MERIDIAN_MODE=dev` before running it.)
  2. A .env file is NOT read automatically. Python does not know the file
     exists; some tool has to parse it. We write one, prove it is ignored, then
     read it with a six-line loader.

No real key is used anywhere. The "key" here is a fake, and it is still masked
in every printed line - masking is a habit, not a response to real danger.
"""
import os
import tempfile
from pathlib import Path

FAKE_KEY = "sk-demo-not-a-real-key-000000000"      # a fake, never a real secret


def mask(value):
    """Never print a secret: show only its first characters."""
    return value[:4] + "..." if len(value) > 4 else value


def load_env_file(path):
    """A minimal .env reader: KEY=VALUE lines, '#' comments, blanks ignored.

    Values are only applied if not already in the environment, so a real
    exported variable always beats the file.
    """
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


def main():
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)

        print("A. configuration lives in the environment, read via os.environ")
        mode = os.environ.get("MERIDIAN_MODE", "<unset>")
        print(f"   os.environ['MERIDIAN_MODE'] = {mode!r}")
        print("   -> exported in the shell (or by a service, or a CI runner), it is there.")

        print()
        print("B. a .env file in the folder is NOT read automatically")
        dotenv = tmp / ".env"
        dotenv.write_text(
            "# local development defaults - NEVER committed to git\n"
            f"MERIDIAN_API_KEY={FAKE_KEY}\n"
            "MERIDIAN_MODE=from-the-file\n",
            encoding="utf-8")
        print(f"   wrote {dotenv.name} with MERIDIAN_API_KEY and MERIDIAN_MODE in it")
        print(f"   os.environ.get('MERIDIAN_API_KEY') -> {os.environ.get('MERIDIAN_API_KEY')!r}")
        print(f"   os.environ['MERIDIAN_MODE'] is still {os.environ['MERIDIAN_MODE']!r}")
        print("   -> Python ignored the file completely. '.env' is a convention that a")
        print("      tool must implement; nothing in the standard library reads it.")

        print()
        print("C. a six-line loader, and the masking habit")
        load_env_file(dotenv)
        key = os.environ["MERIDIAN_API_KEY"]
        print(f"   after load_env_file(): os.environ['MERIDIAN_API_KEY'] = {mask(key)!r} (masked)")
        print(f"   os.environ['MERIDIAN_MODE'] = {os.environ['MERIDIAN_MODE']!r}"
              " (setdefault keeps the exported value)")
        print("   -> the rules that keep keys out of source code:")
        print("      1. never hard-code a key in a .py file (it ends up in git forever);")
        print("      2. read it with os.environ[...] or os.environ.get(...) at runtime;")
        print("      3. keep .env out of git (.gitignore lists it); commit .env.example")
        print("         with placeholder values instead;")
        print("      4. never print or log a key - print masked or nothing at all.")


if __name__ == "__main__":
    main()
