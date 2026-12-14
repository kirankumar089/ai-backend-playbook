"""meridian-core: Meridian's ticket loading and summarising package.

A small, real, installable package built in the packaging lesson. Public API:
    load_jsonl(path)      read a JSON Lines file strictly (any bad line aborts)
    count_by(records, f)  count records per value of a field
    summarize(records)    the one-dict summary Meridian reports
"""
from .tickets import TicketFileError, count_by, load_jsonl, summarize

__version__ = "0.1.0"

__all__ = ["TicketFileError", "count_by", "load_jsonl", "summarize", "__version__"]
