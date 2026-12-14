"""Command-line entry point. Run as: python -m meridian_core <file.jsonl>

`python -m meridian_core` finds this module because a package with a
__main__.py can be run directly - the same convention as `python -m pytest`.
"""
import argparse
import json
import logging
from pathlib import Path
import sys

from . import TicketFileError, __version__, load_jsonl, summarize


def main(argv=None):
    parser = argparse.ArgumentParser(prog="meridian_core",
                                     description="Summarise a ticket JSON Lines file.")
    parser.add_argument("path", type=Path, help="a .jsonl file of ticket records")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="log at DEBUG level")
    args = parser.parse_args(argv)

    # Deterministic format (no timestamps) so output can be compared and captured.
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(name)s %(message)s")
    try:
        summary = summarize(load_jsonl(args.path))
    except OSError as exc:
        print(f"cannot read {args.path}: {exc}", file=sys.stderr)
        return 1
    except TicketFileError as exc:
        print(f"{args.path}: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
