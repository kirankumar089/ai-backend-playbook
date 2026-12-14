"""
Module 3, lesson "Dependencies, packaging and project layout" - logging basics.

    python pycore2_packaging_logging.py

Four things a backend engineer needs on day one of Python logging:
  1. levels: DEBUG < INFO < WARNING < ERROR, and the threshold hides the ones
     below it;
  2. one logger per module: logging.getLogger(__name__);
  3. a deterministic format string (no timestamps here, so the output can be
     compared; a service adds %(asctime)s in its handler configuration);
  4. secrets are never logged - demonstrated with a fake key that stays masked.

Print is fine for throwaway scripts; logging is what a service or a library
uses, because each caller decides the level, the destination and the format.
This script sends log records to stdout so the levels and the explanatory
lines interleave in reading order.
"""
import logging
import sys

FAKE_KEY = "sk-demo-not-a-real-key-000000000"      # a fake, never a real secret


def mask(value):
    return value[:4] + "..." if len(value) > 4 else value


def configure(level):
    """One logger per module; here we use the same one meridian_core would get."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(levelname)s %(name)s %(message)s"))
    logger = logging.getLogger("meridian_core.tickets")
    logger.setLevel(level)
    logger.handlers = [handler]
    logger.propagate = False          # keep the root logger out of the demo
    return logger


def main():
    logger = logging.getLogger("meridian_core.tickets")
    for level, label in ((logging.WARNING, "default: WARNING and above"),
                          (logging.INFO, "INFO and above (a service's usual level)"),
                          (logging.DEBUG, "DEBUG and above (everything, for local work)")):
        configure(level)
        print(f"-- threshold: {label}")
        logger.debug("loaded 29 records (with per-record details)")
        logger.info("loaded 29 records")
        logger.warning("1 line skipped: not valid JSON")
        logger.error("cannot read tickets.jsonl")
        print()

    print("-- the logger is named 'meridian_core.tickets' because the module calls")
    print("   logging.getLogger(__name__) - one logger per module, filterable by name.")
    print()
    print("-- secrets and logging:")
    logger = configure(logging.INFO)
    logger.info("processing ticket T-00042 (subject withheld: never log customer text)")
    logger.info("using API key %s (masked: everything printed about a key must be)", mask(FAKE_KEY))
    logger.warning("BAD pattern, shown to recognise it: passing a key into a log call -")
    logger.warning("   'calling API with key sk-demo-not-a-real-key-000000000'")
    logger.warning("   would put the key on every log sink this service writes to.")


if __name__ == "__main__":
    main()
