# AI Engineering Academy: instructions for Claude Code

This folder is a long-term learning companion for one learner (backend engineer, Java/Spring Boot and FastAPI, new to AI; Windows 11 laptop with an RTX 4050, 6 GB VRAM, 16 GB RAM). Read `LEARNING_GUIDELINES.md` for how it works and `tools/AUTHORING.md` before writing any lesson.

## When the learner opens a session and says "continue" (or similar)

1. Read `PROGRESS.md`, `LEARNING_NOTES.md` and `PROJECT_TRACKER.md`.
2. Tell them in a few lines: what they have completed, what they marked as shaky, what is due for revision, and the next lesson: the first lesson in `PATH` order (see `tools/curriculum.py`; phases 1 to 8, the backfill phase 9 only when they ask) that they have not ticked. If it is not written yet, say so and offer to write it. The order is build-first: use LLMs early, look inside them later.
3. **Do not write the next lesson until they ask.** Each lesson is verified (code run, sources fetched) before the next is built on it.

## Non-negotiables

- **Never tick a lesson, project stage or interview area as complete.** Only the learner does, after the exercise works. "Written" and "complete" are different.
- **Run it before you quote it.** Every number in a lesson comes from a run you did; re-run after any edit and diff.
- **Fetch, don't recall,** any fact about papers, history, products, prices or benchmarks, and record it with the date in `src/references/index.html`. If it could not be read, do not use it. Module 19 and Module 20 must be researched on the day they are written.
- Teach as a complete beginner in AI: why before how, abbreviations expanded, prerequisites linked, no framework before the idea it automates.
- Hardware: every exercise must fit 6 GB VRAM and 16 GB RAM, or say plainly what to rent instead. Never ask for local training of a large model.
- Results on synthetic data demonstrate that code works. Say so wherever they appear.
- Edit `tools/curriculum.py` to change the course shape, not generated files. Then `python3 tools/build.py` and `python3 tools/verify.py <page>`, and look at a screenshot of every diagram in light and dark themes.

## Writing lessons (how phase 1 was done, and what to repeat)

- Quote program output with `<output id="m03/name"/>`, never by pasting: list the script in `tools/captures/<file>.py`, run `python tools/capture.py <module>`, and `python tools/capture.py --check` must pass (set `CAPTURE_PYTHON_TORCH` to an interpreter with PyTorch for the two GPU captures). Mark scripts that print measured seconds `timing=True`.
- After writing, trace every number in the prose to a captured output (a number in prose that no output contains is a defect), and look at every diagram in light and dark themes.
- Facts about the world go on `src/references/index.html` with the date read. When a fetch fails, say so there and do not use the claim. A claim relayed by another author, not re-read, must be labelled as reported.
- Several authors may write in parallel, each in a private copy (`cp -R` the academy to `/tmp/work-<name>`), changing only their own lessons, `examples/`, `assets/img/`, `tools/captures/<own file>.py`, and copying back only those at the end. The coordinator rebuilds, re-verifies every capture, reads every author's report critically, and fixes what the reports got wrong.
- This machine is a Mac; the learner's is Windows with an NVIDIA GPU. Nothing about Windows or CUDA is tested here, and no output may be presented as coming from the learner's machine.
