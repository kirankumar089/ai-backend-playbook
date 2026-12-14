# Foundation scripts for phase 2 (written by the coordinator). Authors add their own capture files; do not edit this one.
# Capture ids are "<examples folder>/<name>". The folder `offline_llm` is a package, so its selftest runs from inside it.
add("m09/bpe_paper_listing")
add("offline_llm/selftest", cmd=["selftest.py"])
