# Authoring a lesson

Lesson sources live in `src/<module-folder>/<lesson-slug>.html`. The slug and title come from `tools/curriculum.py`;
a lesson becomes "written" the moment its source file exists. Then:

```bash
python3 tools/build.py                           # generate pages and trackers, validate structure and links
python3 tools/verify.py <module>/<lesson>.html   # open in headless Chrome/Edge: diagrams render, no JS errors
```

`build.py` exits non-zero on structural problems. `verify.py` catches what only a browser can (a Mermaid syntax error, a script crash).
Neither tells you whether a diagram is *readable*: take a screenshot and look at it, in light and dark theme.

## File shape

```html
<lede>One or two sentences that make the reader want the lesson.</lede>
<objectives><li>Outcome 1</li><li>Outcome 2</li></objectives>
<prereq>What to have read or installed. Optional.</prereq>

<step id="what" title="Your own headline for this step">...</step>
... all 17 steps, in this order ...
```

The 17 step ids, in the required order (they are the 17 items of the brief's teaching format):
`what why relevance internals lifecycle visual analogy numeric python realworld enterprise mistakes proscons alternatives interview exercise senior`.
The build fails if any is missing or out of order. Module review pages (`interview.html`) are exempt and use `<sec>` instead.
Generic pages under `src/projects/` and `src/references/` start with `<page title=".." lede=".."/>` and use `<sec id label title toc>`.

## Tags

| Tag | Purpose |
|---|---|
| `<diagram title=".." caption="..">mermaid</diagram>` | Mermaid source. Good for flowcharts, sequence diagrams, state machines with a simple layout. |
| `<svgdiagram title=".." caption="..">  <svg viewBox role="img" aria-label>..</svg></svgdiagram>` | Hand-drawn SVG, for when Mermaid cannot lay the picture out (side-by-side comparisons, loops with labelled return paths). Use `currentColor` and `var(--accent)` so it works in both themes (the build adds `fill="currentColor"` to the root `<svg>` if you did not, because default black text vanishes on the dark theme; shapes you want unfilled need `fill="none"`); no `<script>`, `<style>` or `<foreignObject>`. |
| `<codeblock lang=".." title=".." level="..">code</codeblock>` | Inline code. `level` is **required** for python, java, sql, yaml, kotlin, javascript, typescript, go. |
| `<codeblock src="examples/m01/X.py" lines="13-31" level=".."/>` | Excerpt of a real file, so the lesson shows code that was actually run. |
| `<output cmd=".." note="..">text</output>` | Terminal output. Only paste output you really produced, and say in `note` what machine and Python version it came from. |
| `<qa level="fundamental\|intermediate\|advanced" q="..">answer</qa>` | Collapsible interview question. |
| `<callout type="key\|tip\|note\|warn\|danger\|misconception\|senior" title="..">` | Highlighted box. |
| `<meridian title="..">` | How this applies to the running project. |
| `<hint title="..">`, `<deep title="..">` | Collapsible hint / deep dive. |
| `<widget name=".." title=".." data="file"/>` | Interactive widget registered in `assets/js/widgets.js`. `data` (optional) names a file in `assets/js/` loaded before the widget; the build fails if it does not exist. |
| `<a href="lesson:m01/what-is-ai">text</a>` | Link to another lesson by id. Becomes plain text with a tooltip if that lesson is not written yet. |

Code `level` values: `conceptual` (shows an idea, may not run), `learning` (small, runs, optimised for clarity),
`production` (what you would ship), `antipattern` (shown so you can recognise it).
Optional codeblock attributes: `hl="4-5,14"` highlights lines (relative to the excerpt), `tab="Python"` groups adjacent blocks into tabs, `nonumbers="true"`.

Inline `` `backticks` `` work inside attribute text (titles, captions) but not inside `<code>`; write `&lt;` and `&gt;` for angle brackets in prose.

## Captured output, function excerpts and figures (use these instead of pasting)

Pasted output goes stale the moment someone edits the script. These three tags keep lessons honest:

| Tag | What it does |
|---|---|
| `<output id="m03/numpy_speed"/>` | Shows the stored output of an example script, with a provenance note generated from the capture (Python version, package versions, platform, date). Create it by listing the script in `tools/captures/<yourfile>.py` (`add("m03/numpy_speed")`, or `add("m03/name", cmd=["script.py", "arg"], timing=True)` for scripts that print measured seconds), then run `python tools/capture.py m03`. The build fails if the capture is missing. `python tools/capture.py --check` re-runs everything and fails if any output changed. |
| `<codeblock src="examples/m03/x.py" fn="load,clean" level="learning"/>` | Shows whole top-level functions, classes or constants by NAME, so the excerpt survives edits that move line numbers. Prefer it to `lines="..."`. |
| `<figimg src="assets/img/m03/name.png" alt=".." title=".." caption=".."/>` | A raster figure (matplotlib output) in the same frame as a diagram. `alt`, `title` and `caption` are all required. Generate the PNG from a script in `examples/`, never by hand, and say in the caption what to notice. |

Capture rules: output must be plain ASCII (a Windows console and a redirected file cannot be assumed to be UTF-8); scripts are run as `python script.py` from their example folder, with `PYTHONHASHSEED=0`; anything that depends on the clock, the network or the machine must be marked `timing=True` or avoided. Never capture a script that calls the real internet: use an in-process server or a mock transport and say so.

Figures: use `examples/m03/figstyle.py` (white background, the seaborn "colorblind" palette, readable sizes). Never encode meaning with colour alone: add markers, line styles or direct labels.

## Rules this academy holds itself to

1. **Run it before you quote it.** Every number in a lesson comes from a run on the machine named in the note. If you did not measure it, say it is an estimate or leave it out. Re-run the script after any edit and diff against the output you quoted.
2. **Check every specific claim in the prose against the data**, not just the headline numbers: counts, "every one of", "only", "none". A sentence that sounds right and was never checked is the commonest error.
3. **Separate what was measured from what is explained.** See the "What this experiment does and does not prove" callout in lesson 1. Results on synthetic data demonstrate that code works; they do not show a method is good in general, and the lesson says so.
4. **Facts about the world are fetched, not recalled.** Dates, titles, authors, product capabilities, prices and benchmarks are read from a primary source on the day the lesson is written, and recorded in `src/references/index.html` with the date. If a source could not be read, say that and do not use the claim.
5. **Diagrams show mechanism.** A diagram must contain information that the surrounding prose does not give more clearly. Label every arrow. Screenshot it in both themes. Mermaid shrinks wide diagrams to unreadable text and cannot place two sibling subgraphs well: prefer `flowchart TB`, at most four nodes across, or draw it as `<svgdiagram>`.
6. **Explain why before how**, expand acronyms on first use, and never rely on a term an earlier lesson has not introduced.
7. **State the cost.** Every technology gets "what does it cost to run" and "when is it unnecessary".
8. **Exercises have a reference solution** in `examples/<module>/solutions/`, and any claim the exercise invites the reader to check has been checked.
9. **Never mark a lesson complete.** "Written" is a file that exists. "Complete" is the learner's tick, after the exercise works.
10. **Keep example output deterministic.** Seed random generators, and sort anything that iterates a `set` or `dict` whose order depends on string hashing (test with `PYTHONHASHSEED=1`, `2`, `3`).

## Writing a lesson that sits early on the build-first path

Some lessons are taught before the theory they would normally lean on. Check `LESSON_REQUIRES` and the lesson's phase in `tools/curriculum.py` before writing, and obey it:

- A lesson may only use ideas from lessons earlier on the path. If you need an idea that comes later, either explain it in a paragraph where it is used and say where it is taught properly, or ask for the path to change. Never silently rely on it.
- `m09` lessons in phase 2 (tokens, context window, sampling, quantisation) must be written for someone who has **not** yet met attention, neural networks or embeddings. `m05/evaluation-metrics` (phase 5) must need only Lesson 1.
- When a lesson uses a tool as a black box before it is taught (for example PCA on embeddings, a pretrained embedding model), say so in plain words and link to where it is explained.

## Adding or changing the course shape

Edit `tools/curriculum.py` only (modules, lessons, hours, the PATH order, phases, project stages, roles). If you are one of several authors working at once, do not edit it: report the change you need. Everything else regenerates, including the Markdown trackers (your ticks in them are preserved). Module numbers `m00..m21` follow the original brief (m00 is the addition) and must not change.
