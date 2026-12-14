# Authoring a lesson

Lesson sources live in `src/<module-slug>/<lesson-slug>.html`. The slug and title come from `tools/curriculum.py`;
a lesson becomes "ready" the moment its source file exists. Then:

```bash
python3 tools/build.py                       # generate pages, validate structure and links
python3 tools/verify.py <module>/<lesson>.html   # open in headless Chrome: diagrams render, no JS errors
```

`build.py` exits non-zero on structural problems. `verify.py` catches what only a browser can (a Mermaid syntax error, a script crash).
Neither tells you whether a diagram is *readable*: take a screenshot and look at it.

## File shape

```html
<lede>One or two sentences that make the reader want the lesson.</lede>
<objectives><li>Outcome 1</li><li>Outcome 2</li></objectives>
<prereq>What to have read or installed. Optional.</prereq>

<step id="what" title="Your own headline for this step">...</step>
... all 14 steps, in this order ...
```

The 14 step ids, in the required order:
`what why internals how visual analogy example enterprise mistakes when alternatives interview exercise senior`.
The build fails if any is missing or out of order. Module review pages (`interview.html`) are exempt and use `<sec>` instead.
Generic pages under `src/projects/` start with `<page title=".." lede=".."/>` and also use `<sec id label title toc>`.

## Tags

| Tag | Purpose |
|---|---|
| `<diagram title=".." caption="..">mermaid</diagram>` | Mermaid source. Title is required. Caption says what to *notice*. |
| `<codeblock lang=".." title=".." level="..">code</codeblock>` | Inline code. `level` is **required** for java, python, sql, yaml, kotlin, javascript, typescript, go. |
| `<codeblock src="examples/m01/X.java" lines="13-31" level=".."/>` | Excerpt of a real file, so the lesson shows code that was actually compiled and run. |
| `<output cmd=".." note="..">text</output>` | Terminal output. Only paste output you really produced, and say in `note` what machine it came from. |
| `<qa level="fundamental\|intermediate\|advanced" q="..">answer</qa>` | Collapsible interview question. |
| `<callout type="key\|tip\|note\|warn\|danger\|misconception\|senior" title="..">` | Highlighted box. |
| `<campushub title="..">` | How this applies to the running project. |
| `<hint title="..">`, `<deep title="..">` | Collapsible hint / deep dive. |
| `<widget name=".." title=".."/>` | Interactive widget registered in `assets/js/widgets.js`. |
| `<a href="lesson:m01/thread-pools">text</a>` | Link to another lesson by id. Becomes plain text with a tooltip if that lesson is not written yet. |

Code `level` values, matching the brief's three kinds plus one: `conceptual` (shows an idea, may not run),
`learning` (small, runs, optimised for clarity), `production` (what you would ship), `antipattern` (shown so you can recognise it).
Optional codeblock attributes: `hl="4-5,14"` highlights lines (relative to the excerpt), `tab="Java"` groups adjacent blocks into tabs, `nonumbers="true"`.

Inline `` `backticks` `` work inside attribute text (titles, captions) but not inside `<code>`; write `&lt;` and `&gt;` for angle brackets in prose.

## Rules this academy holds itself to

1. **Run it before you quote it.** Every number in a lesson comes from a run on the machine named in the note. If you did not measure it, say it is an estimate or leave it out.
2. **Separate what was measured from what is explained.** See the "What this experiment does and does not prove" callout in lesson 1.
3. **Diagrams show mechanism.** A diagram must contain information that the surrounding prose does not give more clearly. Prefer `flowchart TB` or at most four nodes across; wide left-to-right diagrams shrink to unreadable text.
4. **Explain why before how**, expand acronyms on first use, and never rely on a term that an earlier lesson has not introduced.
5. **State the cost.** Every technology gets "what does it cost to operate" and "when is it unnecessary".
6. Exercises have a reference solution in `examples/<module>/solutions/`, and any claim the exercise invites the reader to check has been checked.

## Adding or changing the course shape

Edit `tools/curriculum.py` only (modules, lessons, hours, study order, phases). Everything else regenerates. Module numbers `m01..m17` follow the original brief and must not change.
