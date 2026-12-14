#!/usr/bin/env python3
"""
Build the AI Engineering Academy.

    python3 tools/build.py            build everything, run validation
    python3 tools/build.py --check    validate only (no files written)

Inputs   tools/curriculum.py          the course shape (single source of truth)
         src/<module>/<lesson>.html   lesson sources written with the tags documented in tools/AUTHORING.md
         src/projects/*.html          generic pages (<page title=".." lede=".."/>)
Outputs  index.html, roadmap.html, <module>/index.html, <module>/<lesson>.html, projects/*.html,
         exercises/index.html, diagrams/index.html, interview-preparation/index.html,
         assets/js/curriculum.js, README.md, roadmap.md, PROGRESS.md

A lesson is "ready" when its source file exists. Builds fail (non-zero exit) on structural problems.
"""
import html as H
import math
import os
import re
import sys
import textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curriculum as C  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

STEPS = [
    ("what", "What is it?"), ("why", "Why does it exist?"), ("relevance", "Why an AI engineer should learn it"),
    ("internals", "How does it work internally?"), ("lifecycle", "The complete execution lifecycle"),
    ("visual", "Visual explanation"), ("analogy", "Everyday analogy"), ("numeric", "Numerical example"),
    ("python", "Python implementation"), ("realworld", "Real-world application"), ("enterprise", "Enterprise use case"),
    ("mistakes", "Misconceptions and common mistakes"), ("proscons", "Advantages and disadvantages"),
    ("alternatives", "Alternatives and trade-offs"), ("interview", "Interview questions and answers"),
    ("exercise", "Hands-on exercise"), ("senior", "Senior engineer perspective"),
]
STEP_IDS = [s for s, _ in STEPS]
STEP_LABEL = dict(STEPS)
SEC_COLORS = ["what", "why", "internals", "lifecycle", "visual", "analogy", "numeric", "enterprise", "mistakes", "proscons"]

LEVELS = {
    "conceptual": "Conceptual example",
    "learning": "Learning implementation",
    "production": "Production-style",
    "antipattern": "Anti-pattern: do not copy",
}
LEVEL_REQUIRED_LANGS = {"java", "python", "kotlin", "javascript", "typescript", "sql", "yaml", "go"}
EXTRA_LANG_PACKS = {"dockerfile", "nginx", "http", "properties", "groovy", "gradle", "protobuf"}

ERRORS, WARNINGS = [], []


def err(where, msg):
    ERRORS.append(f"{where}: {msg}")


def warn(where, msg):
    WARNINGS.append(f"{where}: {msg}")


# ----------------------------------------------------------------------------- curriculum
def load_curriculum():
    mods = []
    for m in C.MODULES:
        m = dict(m)
        lessons = [dict(l) for l in m["lessons"]]
        if m.get("review", True):
            lessons.append(dict(slug="interview", title="Module review & interview preparation",
                                covers="Fundamental, intermediate and advanced questions; debugging and design scenarios; senior follow-ups",
                                hours=3.0, kind="review"))
        for l in lessons:
            l["id"] = f'{m["id"]}/{l["slug"]}'
            l["path"] = f'{m["slug"]}/{l["slug"]}.html'
            l["ready"] = (SRC / m["slug"] / f'{l["slug"]}.html').exists()
            l.setdefault("kind", "lesson")
            l.setdefault("later", False)
        m["lessons"] = lessons
        m["path"] = f'{m["slug"]}/index.html'
        mods.append(m)
    return mods


MODS = load_curriculum()
MOD = {m["id"]: m for m in MODS}
LESSON = {l["id"]: (m, l) for m in MODS for l in m["lessons"]}
PHASE = {p["id"]: p for p in C.PHASES}
PHASE_NO = {p["id"]: i for i, p in enumerate(C.PHASES, 1)}


def resolve_path():
    """Turn C.PATH into SEGMENTS (phase, module, chosen lessons, why) and SEQ (every lesson, in study order).
    Every lesson must be placed exactly once; a module may appear in several phases."""
    placed, segments, seq = set(), [], []
    for phase_id, mid, which, why in C.PATH:
        if phase_id not in PHASE or mid not in MOD:
            err("curriculum", f"PATH entry has unknown phase or module: {phase_id} {mid}")
            continue
        mod = MOD[mid]
        lessons = mod["lessons"]
        deferred = lambda l: bool(l.get("later")) or (l["kind"] == "review" and mod.get("review_later"))
        if which == "*":
            chosen = [l for l in lessons if l["id"] not in placed and not deferred(l)]
        elif which == "later":
            chosen = [l for l in lessons if l["id"] not in placed and deferred(l)]
        else:
            bad = [x for x in which if x not in {l["slug"] for l in lessons}]
            if bad:
                err("curriculum", f"PATH {phase_id}/{mid} names unknown lessons {bad}")
            dup = sorted({x for x in which if which.count(x) > 1} | {x for x in which if f"{mid}/{x}" in placed})
            if dup:
                err("curriculum", f"PATH places {mid} lessons twice: {dup}")
            chosen = [l for l in lessons if l["slug"] in which and l["id"] not in placed]
        if not chosen:
            err("curriculum", f"PATH entry {phase_id}/{mid}/{which if isinstance(which, str) else 'list'} selects no lessons")
            continue
        for l in chosen:
            placed.add(l["id"])
            l["phase"] = phase_id
            l["backfill"] = phase_id == C.BACKFILL_PHASE
            seq.append(l)
        segments.append(dict(phase=phase_id, mid=mid, lessons=chosen, why=why, backfill=phase_id == C.BACKFILL_PHASE,
                             hours=sum(l["hours"] for l in chosen)))
    for m in MODS:
        for l in m["lessons"]:
            if l["id"] not in placed:
                err("curriculum", f'lesson {l["id"]} is not placed by PATH')
    return segments, seq


SEGMENTS, SEQ = resolve_path()
POS = {l["id"]: i for i, l in enumerate(SEQ)}
MODORDER = list(dict.fromkeys(s["mid"] for s in SEGMENTS))          # modules by first appearance on the path


# ----------------------------------------------------------------------------- helpers
def esc(s):
    return H.escape(s, quote=True)


def code_md(s):
    """Plain text -> HTML-escaped text with `backticks` turned into <code>."""
    return re.sub(r"`([^`]+)`", lambda m: f"<code>{H.escape(m.group(1), quote=False)}</code>", H.escape(s, quote=False))


def attrs_of(s):
    return {k: H.unescape(v) for k, v in re.findall(r'([\w-]+)="([^"]*)"', s)}


def relpath(from_dir, to_path):
    return os.path.relpath(ROOT / to_path, ROOT / from_dir).replace(os.sep, "/")


def hours_fmt(h):
    return f"{h:g} h"


def strip_tags(s):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def write(path, text):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


# ----------------------------------------------------------------------------- source tags -> HTML
class Ctx:
    def __init__(self, where, page_dir):
        self.where = where
        self.page_dir = page_dir          # directory of the output page, relative to ROOT ("" or "fundamentals")
        self.diagrams = []                # (title, caption, mermaid source)
        self.svgs = []                    # (title, caption, svg markup): hand-drawn diagrams
        self.imgs = []                    # (title, caption, src, alt): raster figures
        self.qas = {"fundamental": 0, "intermediate": 0, "advanced": 0}
        self.codeblocks = 0
        self.widgets = 0
        self.widget_data = set()          # assets/js/<name>.js files that widgets on this page read
        self.langs = set()
        self.step_count = 0
        self.has_mermaid = False


def render_codeblock(m, ctx):
    a = attrs_of(m.group(1))
    body = m.group(3)
    lang = a.get("lang", "")
    if a.get("src"):
        f = ROOT / a["src"]
        if not f.exists():
            err(ctx.where, f'codeblock src not found: {a["src"]}')
            return ""
        text = f.read_text(encoding="utf-8").rstrip("\n")
        lines = text.split("\n")
        start = 1
        if a.get("fn"):
            import ast
            tree = ast.parse(text)
            want, picked = [x.strip() for x in a["fn"].split(",")], []
            defs = {n.name: n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            assigns = {t.id: n for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
            for w in want:
                node = defs.get(w) or assigns.get(w)
                if node is None:
                    err(ctx.where, f'codeblock fn="{w}" not found in {a["src"]}')
                    continue
                first = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
                picked.append("\n".join(lines[first - 1:node.end_lineno]))
            lines = "\n\n".join(picked).split("\n")
            a.setdefault("title", f'{f.name}: {", ".join(want)}')
            a.setdefault("nonumbers", "true")
        if a.get("lines"):
            lo, _, hi = a["lines"].partition("-")
            lo, hi = int(lo), int(hi or lo)
            lines = lines[lo - 1:hi]
            start = lo
        text = "\n".join(lines)
        if not lang:
            lang = {".java": "java", ".py": "python", ".sql": "sql", ".yml": "yaml", ".yaml": "yaml"}.get(f.suffix, "")
        a.setdefault("title", f.name + (f' (lines {a["lines"]})' if a.get("lines") else ""))
    else:
        text = textwrap.dedent((body or "").strip("\n")).rstrip()
        start = int(a.get("start", 1))
    level = a.get("level", "")
    if level and level not in LEVELS:
        err(ctx.where, f'unknown codeblock level "{level}"')
    if lang in LEVEL_REQUIRED_LANGS and not level:
        err(ctx.where, f'codeblock "{a.get("title", lang)}" ({lang}) needs level= conceptual|learning|production|antipattern')
    ctx.codeblocks += 1
    if lang:
        ctx.langs.add(lang)
    badge = f'<span class="level {level}">{LEVELS[level]}</span>' if level in LEVELS else ""
    title = a.get("title", "")
    extra = ""
    for k in ("tab", "hl", "marks"):
        if a.get(k):
            extra += f' data-{k}="{esc(a[k])}"'
    if start != 1:
        extra += f' data-start="{start}"'
    if a.get("nonumbers") == "true":
        extra += " data-nonumbers"
    return (f'<div class="code-block" data-lang="{esc(lang)}"{extra}>'
            f'<div class="code-bar"><span class="code-title">{esc(title)}</span>{badge}'
            f'<span class="code-lang">{esc(lang)}</span><button class="copy-btn" type="button">Copy</button></div>'
            f'<pre><code>{H.escape(text, quote=False)}</code></pre></div>')


PLATFORM_LABEL = {"Darwin arm64": "macOS (Apple silicon)", "Darwin x86_64": "macOS (Intel)", "Windows AMD64": "Windows 11", "Linux x86_64": "Linux"}


def captured_output(cid, ctx):
    """Text and a generated provenance note for <output id="m03/name"/>, from tools/capture.py."""
    import json as _json
    d, name = cid.split("/")
    t, mj = ROOT / "examples" / d / "out" / f"{name}.txt", ROOT / "examples" / d / "out" / f"{name}.json"
    if not t.exists() or not mj.exists():
        err(ctx.where, f'output id="{cid}": no captured output (run tools/capture.py)')
        return "", ""
    meta = _json.loads(mj.read_text(encoding="utf-8"))
    pk = ", ".join(f"{k} {v}" for k, v in meta["packages"].items())
    note = (f'Captured by `tools/capture.py` on {meta["captured"]}: Python {meta["python"]}'
            f'{", " + pk if pk else ""}, {PLATFORM_LABEL.get(meta["platform"], meta["platform"])}.'
            + (" The timings are specific to that machine; yours will differ, and the pattern is what matters." if meta["timing"] else ""))
    return t.read_text(encoding="utf-8").rstrip("\n"), note


def render_output(m, ctx):
    a = attrs_of(m.group(1))
    if a.get("id"):
        text, auto = captured_output(a["id"], ctx)
        a.setdefault("note", auto)
    else:
        text = textwrap.dedent((m.group(2) or "").strip("\n")).rstrip()
    note = f'<div class="code-note">{code_md(a["note"])}</div>' if a.get("note") else ""
    ctx.codeblocks += 1
    return (f'<div class="code-block output" data-nonumbers data-lang="">'
            f'<div class="code-bar"><span class="code-title">{esc(a.get("cmd", ""))}</span><span class="code-lang">output</span>'
            f'<button class="copy-btn" type="button">Copy</button></div><pre><code>{H.escape(text, quote=False)}</code></pre>{note}</div>')


def render_diagram(m, ctx):
    a = attrs_of(m.group(1))
    src = textwrap.dedent(m.group(2).strip("\n")).rstrip()
    title, cap = a.get("title", ""), a.get("caption", "")
    if not title:
        err(ctx.where, "diagram without title=")
    ctx.has_mermaid = True
    ctx.diagrams.append((title, cap, src))
    caption = f'<strong>{code_md(title)}.</strong> {code_md(cap)}' if cap else f'<strong>{code_md(title)}</strong>'
    return (f'<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span>'
            f'<div class="mermaid" data-src="{esc(src)}" role="img" aria-label="{esc(title)}"></div>'
            f'<noscript><pre>{H.escape(src, quote=False)}</pre></noscript></div>'
            f'<figcaption>{caption}</figcaption></figure>')


def render_svgdiagram(m, ctx):
    """Hand-drawn inline SVG for diagrams Mermaid cannot lay out well. The svg must set role, aria-label and a viewBox."""
    a = attrs_of(m.group(1))
    svg = textwrap.dedent(m.group(2).strip("\n")).rstrip()
    title, cap = a.get("title", ""), a.get("caption", "")
    if not title:
        err(ctx.where, "svgdiagram without title=")
    if "viewBox" not in svg or 'role="img"' not in svg or "aria-label" not in svg:
        err(ctx.where, f'svgdiagram "{title}" needs viewBox, role="img" and aria-label on the <svg>')
    if re.search(r"<(script|style|foreignObject)\b", svg):
        err(ctx.where, f'svgdiagram "{title}" must not contain script, style or foreignObject')
    # Theme safety: SVG text and shapes default to black fill, which vanishes on the dark theme. Give the root svg
    # fill="currentColor" (the page's text colour) unless the author set a fill there; shapes that need no fill say fill="none".
    root = re.match(r"<svg\b[^>]*>", svg)
    if root and not re.search(r"\sfill=", root.group(0)):
        svg = svg.replace("<svg", '<svg fill="currentColor"', 1)
    ctx.svgs.append((title, cap, svg))
    caption = f'<strong>{code_md(title)}.</strong> {code_md(cap)}' if cap else f'<strong>{code_md(title)}</strong>'
    return (f'<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span>{svg}</div>'
            f'<figcaption>{caption}</figcaption></figure>')


def render_figimg(m, ctx):
    """A raster figure (for example matplotlib output) in the same frame as a diagram. alt, title and caption are required."""
    a = attrs_of(m.group(1))
    for k in ("src", "alt", "title", "caption"):
        if not a.get(k):
            err(ctx.where, f'figimg needs {k}=')
    if a.get("src") and not (ROOT / a["src"]).exists():
        err(ctx.where, f'figimg src not found: {a["src"]} (generate it first)')
    ctx.imgs.append((a.get("title", ""), a.get("caption", ""), a.get("src", ""), a.get("alt", "")))
    return (f'<figure class="diagram"><div class="diagram-body"><img src="{relpath(ctx.page_dir, a.get("src", ""))}" alt="{esc(a.get("alt", ""))}" loading="lazy"></div>'
            f'<figcaption><strong>{code_md(a.get("title", ""))}.</strong> {code_md(a.get("caption", ""))}</figcaption></figure>')


def render_qa(m, ctx):
    a = attrs_of(m.group(1))
    level = a.get("level", "")
    if level not in ctx.qas:
        err(ctx.where, f'qa level must be fundamental|intermediate|advanced, got "{level}"')
    else:
        ctx.qas[level] += 1
    return (f'<details class="qa"><summary><span class="qa-tag {level}">{level}</span>{code_md(a.get("q", ""))}</summary>'
            f'<div class="answer">{m.group(2)}</div></details>')


def render_widget(m, ctx):
    a = attrs_of(m.group(1))
    ctx.widgets += 1
    if a.get("data"):
        if not (ROOT / "assets" / "js" / f'{a["data"]}.js').exists():
            err(ctx.where, f'widget data file assets/js/{a["data"]}.js not found (generate it first)')
        ctx.widget_data.add(a["data"])
    return (f'<div class="widget"><div class="widget-head">{code_md(a.get("title", "Interactive"))}<span class="pill accent">Interactive</span></div>'
            f'<div class="widget-body" data-widget="{esc(a["name"])}"></div></div>')


def render_callout(m, ctx):
    a = attrs_of(m.group(1))
    kind = a.get("type", "note")
    labels = {"tip": "Tip", "note": "Note", "warn": "Watch out", "danger": "Danger", "misconception": "Common misconception",
              "senior": "Senior engineer's note", "key": "Key idea"}
    title = a.get("title") or labels.get(kind, "Note")
    return f'<div class="callout {kind}"><p class="callout-title">{code_md(title)}</p>{m.group(2)}</div>'


def render_meridian(m, ctx):
    a = attrs_of(m.group(1))
    return (f'<div class="sms-box"><header><span class="sms-badge">MERIDIAN</span>{code_md(a.get("title", "How this applies to our project"))}</header>'
            f'{m.group(2)}</div>')


def render_details(cls, default):
    def fn(m, ctx):
        a = attrs_of(m.group(1))
        body_cls = {"hint": "hint-body", "deep": "deep-body"}[cls]
        return (f'<details class="{cls}"><summary>{code_md(a.get("title", default))}</summary>'
                f'<div class="{body_cls}">{m.group(2)}</div></details>')
    return fn


def expand_inline_tags(text, ctx):
    text = re.sub(r"<codeblock\b([^>]*?)(/>|>(.*?)</codeblock>)", lambda m: render_codeblock(m, ctx), text, flags=re.S)
    text = re.sub(r"<output\b([^>]*?)(?:/>|>(.*?)</output>)", lambda m: render_output(m, ctx), text, flags=re.S)
    text = re.sub(r"<diagram\b([^>]*)>(.*?)</diagram>", lambda m: render_diagram(m, ctx), text, flags=re.S)
    text = re.sub(r"<svgdiagram\b([^>]*)>(.*?)</svgdiagram>", lambda m: render_svgdiagram(m, ctx), text, flags=re.S)
    text = re.sub(r"<figimg\b([^>]*?)/>", lambda m: render_figimg(m, ctx), text, flags=re.S)
    text = re.sub(r"<widget\b([^>]*?)/>", lambda m: render_widget(m, ctx), text, flags=re.S)
    for _ in range(3):                                   # callouts may nest one level of other custom tags
        text = re.sub(r"<callout\b([^>]*)>(.*?)</callout>", lambda m: render_callout(m, ctx), text, flags=re.S)
    text = re.sub(r"<qa\b([^>]*)>(.*?)</qa>", lambda m: render_qa(m, ctx), text, flags=re.S)
    text = re.sub(r"<hint\b([^>]*)>(.*?)</hint>", lambda m: render_details("hint", "Hint")(m, ctx), text, flags=re.S)
    text = re.sub(r"<deep\b([^>]*)>(.*?)</deep>", lambda m: render_details("deep", "Go deeper")(m, ctx), text, flags=re.S)
    text = re.sub(r"<meridian\b([^>]*)>(.*?)</meridian>", lambda m: render_meridian(m, ctx), text, flags=re.S)
    # idempotent: unwrap any hand-written .table-wrap first, then wrap every table exactly once
    text = re.sub(r'<div class="table-wrap">\s*(<table\b.*?</table>)\s*</div>', r"\1", text, flags=re.S)
    text = re.sub(r"<table\b", '<div class="table-wrap"><table', text)
    text = text.replace("</table>", "</table></div>")
    return text


def resolve_lesson_links(text, ctx):
    def fn(m):
        lid, frag, label = m.group(1), m.group(2) or "", m.group(3)
        if lid not in LESSON:
            err(ctx.where, f"link to unknown lesson {lid}")
            return label
        _, l = LESSON[lid]
        if not l["ready"]:
            return f'<span class="soft-link" title="Planned lesson: not written yet">{label}</span>'
        return f'<a href="{relpath(ctx.page_dir, l["path"])}{frag}">{label}</a>'
    return re.sub(r'<a\s+href="lesson:([^"#]+)(#[^"]*)?">(.*?)</a>', fn, text, flags=re.S)


def expand_steps(text, ctx, require_all):
    out, seen = [], []

    def fn(m):
        a = attrs_of(m.group(1))
        sid = a.get("id", "")
        if sid not in STEP_LABEL:
            err(ctx.where, f'unknown step id "{sid}"')
            return ""
        seen.append(sid)
        n = STEP_IDS.index(sid) + 1
        title = a.get("title") or STEP_LABEL[sid]
        ctx.step_count += 1
        return (f'<section class="step" data-step="{sid}" id="step-{sid}"><div class="step-head"><span class="step-chip">{n}</span>'
                f'<span class="step-label">{STEP_LABEL[sid]}</span></div>'
                f'<h2 data-toc="{n}. {esc(STEP_LABEL[sid])}">{code_md(title)}</h2>{m.group(2)}</section>')
    text = re.sub(r"<step\b([^>]*)>(.*?)</step>", fn, text, flags=re.S)
    if require_all and seen != STEP_IDS:
        missing = [s for s in STEP_IDS if s not in seen]
        err(ctx.where, f"steps must be all 17, in order. missing={missing} order_ok={[s for s in seen if s in STEP_IDS] == sorted((s for s in seen if s in STEP_IDS), key=STEP_IDS.index)}")
    return text


def expand_secs(text, ctx):
    n = [0]

    def fn(m):
        a = attrs_of(m.group(1))
        n[0] += 1
        color = SEC_COLORS[(n[0] - 1) % len(SEC_COLORS)]
        sid = a.get("id") or f"sec{n[0]}"
        return (f'<section class="step" data-step="{color}" id="sec-{sid}"><div class="step-head"><span class="step-chip">{n[0]}</span>'
                f'<span class="step-label">{esc(a.get("label", ""))}</span></div>'
                f'<h2 data-toc="{n[0]}. {esc(a.get("toc") or a.get("title", ""))}">{code_md(a.get("title", ""))}</h2>{m.group(2)}</section>')
    return re.sub(r"<sec\b([^>]*)>(.*?)</sec>", fn, text, flags=re.S)


def check_leftovers(html_text, ctx):
    for tag in ("step", "sec", "diagram", "svgdiagram", "figimg", "codeblock", "output", "qa", "hint", "deep", "callout", "meridian", "widget", "lede", "objectives", "prereq", "page"):
        if re.search(rf"</?{tag}\b", html_text):
            err(ctx.where, f"unprocessed <{tag}> tag left in output (unclosed or misplaced?)")


# ----------------------------------------------------------------------------- page shell
NAV = [("index.html", "Dashboard", "dash"), ("roadmap.html", "Roadmap", "road"), ("projects/meridian.html", "Meridian", "proj"),
       ("interview-preparation/index.html", "Interview prep", "int"), ("exercises/index.html", "Exercises", "ex"), ("diagrams/index.html", "Diagrams", "dia"), ("references/index.html", "Sources", "ref")]

THEME_BOOT = ("<script>(function(){var r=document.documentElement;try{var t=localStorage.getItem('academy.theme')||"
              "(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');r.setAttribute('data-theme',t);"
              "if(localStorage.getItem('academy.code')==='dark')r.setAttribute('data-code','dark');}"
              "catch(e){r.setAttribute('data-theme','light');}})();</script>")

SVG_SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
SVG_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>'
SVG_THEME = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'


def shell(*, title, page_dir, body, active="", sidebar="", toc=False, scripts_body=None, langs=(), mermaid=False, widgets=False, description="", widget_data=()):
    up = "../" * (page_dir.count("/") + 1) if page_dir else ""
    base = up if up else "./"
    root_attr = (up.rstrip("/") or ".")
    nav = "".join(f'<a href="{base}{href}" class="{"active" if key == active else ""}">{label}</a>' for href, label, key in NAV)
    langs_js = "".join(f'<script src="{base}assets/vendor/lang-{l}.min.js"></script>' for l in sorted(set(langs) & EXTRA_LANG_PACKS))
    scripts = [f'<script src="{base}assets/js/curriculum.js"></script>',
               f'<script src="{base}assets/vendor/highlight.min.js"></script>', langs_js]
    if mermaid:
        scripts.append(f'<script src="{base}assets/vendor/mermaid.min.js"></script>')
    for name in sorted(widget_data):
        scripts.append(f'<script src="{base}assets/js/{name}.js"></script>')
    if widgets:
        scripts.append(f'<script src="{base}assets/js/widgets.js"></script>')
    scripts.append(f'<script src="{base}assets/js/academy.js"></script>')
    side = f'<nav class="sidebar" aria-label="Lessons">{sidebar}</nav>' if sidebar else ""
    toc_html = '<aside class="toc" aria-label="On this page"><div class="toc-title">On this page</div><div id="toc-list"></div></aside>' if toc else ""
    shell_cls = "shell" if sidebar else ""
    inner = f'<div class="{shell_cls}">{side}<main class="content">{body}</main>{toc_html}</div>' if sidebar else body
    return f"""<!doctype html>
<html lang="en" data-root="{root_attr}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · {esc(C.COURSE['name'])}</title>
<meta name="description" content="{esc(description or title)}">
{THEME_BOOT}
<link rel="stylesheet" href="{base}assets/css/academy.css">
</head>
<body>
<header class="topbar">
  <button class="icon-btn" id="sidebar-toggle" aria-label="Toggle lesson list">{SVG_MENU}</button>
  <a class="brand" href="{base}index.html"><span class="brand-mark">{C.COURSE["mark"]}</span><span>{esc(C.COURSE["name"])}</span></a>
  <nav class="topnav" aria-label="Main">{nav}</nav>
  <span class="topbar-spacer"></span>
  <button class="icon-btn" id="search-btn" aria-label="Search lessons (press /)">{SVG_SEARCH}<span>Search</span></button>
  <button class="icon-btn" id="code-toggle" aria-label="Toggle dark code blocks" title="Dark code blocks">{{ }}</button>
  <button class="icon-btn" id="theme-toggle" aria-label="Toggle light and dark theme">{SVG_THEME}</button>
</header>
<div class="reading-progress"><span></span></div>
{inner}
{"".join(scripts)}
</body>
</html>
"""


def sidebar_for(mod, current_id):
    items = []
    n = 0
    for l in mod["lessons"]:
        is_review = l["kind"] == "review"
        if not is_review:
            n += 1
        label = "★" if is_review else str(n)
        cls = "nav-item" + (" current" if l["id"] == current_id else "") + ("" if l["ready"] else " soon")
        href = l["path"].split("/", 1)[1]
        # planned lessons have no page yet, so they are not links
        tag, open_attr = ("a", f' href="{href}"') if l["ready"] else ("span", ' class="nav-link-planned"')
        when = " · backfill" if l.get("backfill") else f' · phase {PHASE_NO[l["phase"]]}'
        items.append(f'<li class="{cls}" data-lesson="{l["id"]}"><{tag}{open_attr} style="display:flex;gap:10px;align-items:flex-start;padding:8px 10px"><span class="nav-num">{label}</span>'
                     f'<span>{esc(l["title"])}<span class="nav-meta">{hours_fmt(l["hours"])}{when}{"" if l["ready"] else " · planned"}</span></span></{tag}></li>')
    allm = []
    for m in MODS:
        ready = sum(1 for l in m["lessons"] if l["ready"])
        allm.append(f'<li class="nav-item{" current" if m["id"] == mod["id"] else ""}"><a href="../{m["path"]}"><span class="nav-num">{m["num"]}</span>'
                    f'<span>{esc(m["short"])}<span class="nav-meta">{ready}/{len(m["lessons"])} ready</span></span></a></li>')
    return (f'<div class="nav-group-title"><a href="index.html">Module {mod["num"]} · {esc(mod["short"])}</a></div><ul class="nav-list">{"".join(items)}</ul>'
            f'<details class="nav-modules"><summary>All modules</summary><ul class="nav-list">{"".join(allm)}</ul></details>')


def sequence_neighbors(lid):
    """Previous/next page across the whole course, in build-first study order (backfill lessons come last)."""
    i = POS[lid]
    return (SEQ[i - 1] if i > 0 else None), (SEQ[i + 1] if i + 1 < len(SEQ) else None)


def pager_html(lid, page_dir):
    prev, nxt = sequence_neighbors(lid)

    def link(l, cls, label):
        if not l:
            return "<span></span>"
        m = LESSON[l["id"]][0]
        if l["ready"]:
            return f'<a class="{cls}" href="{relpath(page_dir, l["path"])}"><span class="dir">{label}</span><span class="ttl">{esc(l["title"])}</span></a>'
        # next lesson not written yet: send the learner to the module overview instead of a dead page
        return (f'<a class="{cls}" href="{relpath(page_dir, m["path"])}"><span class="dir">{label} · coming soon</span>'
                f'<span class="ttl">{esc(l["title"])}</span></a>')
    return f'<nav class="pager" aria-label="Lesson navigation">{link(prev, "prev", "Previous")}{link(nxt, "next", "Next")}</nav>'


# ----------------------------------------------------------------------------- lesson pages
def parse_lesson_source(text):
    lede = re.search(r"<lede>(.*?)</lede>", text, flags=re.S)
    obj = re.search(r"<objectives>(.*?)</objectives>", text, flags=re.S)
    prereq = re.search(r"<prereq>(.*?)</prereq>", text, flags=re.S)
    text = re.sub(r"<lede>.*?</lede>|<objectives>.*?</objectives>|<prereq>.*?</prereq>", "", text, flags=re.S)
    return (lede.group(1).strip() if lede else "", obj.group(1).strip() if obj else "", prereq.group(1).strip() if prereq else "", text)


def build_lesson(mod, lesson, index_in_module, total):
    src_path = SRC / mod["slug"] / f'{lesson["slug"]}.html'
    where = f'src/{mod["slug"]}/{lesson["slug"]}.html'
    page_dir = mod["slug"]
    ctx = Ctx(where, page_dir)
    lede, obj, prereq, body = parse_lesson_source(src_path.read_text(encoding="utf-8"))
    is_review = lesson["kind"] == "review"
    if not lede:
        err(where, "missing <lede>")
    if not is_review and not obj:
        err(where, "missing <objectives>")
    body = expand_inline_tags(body, ctx)
    body = expand_steps(body, ctx, require_all=not is_review)
    body = expand_secs(body, ctx)
    body = resolve_lesson_links(body, ctx)
    lede = resolve_lesson_links(lede, ctx)
    prereq = resolve_lesson_links(prereq, ctx)
    check_leftovers(body, ctx)

    if not is_review:
        if len(ctx.diagrams) + len(ctx.svgs) + len(ctx.imgs) < 3:
            warn(where, f"only {len(ctx.diagrams) + len(ctx.svgs) + len(ctx.imgs)} diagrams or figures (aim for 3+)")
        if ctx.qas["fundamental"] + ctx.qas["intermediate"] + ctx.qas["advanced"] < 4:
            warn(where, "fewer than 4 interview questions")
        if ctx.codeblocks < 2:
            warn(where, "fewer than 2 code blocks")
    else:
        for k, v in ctx.qas.items():
            if v < 3:
                warn(where, f"module review has only {v} {k} questions (aim for 3+)")

    num_label = "Module review" if is_review else f"Lesson {index_in_module} of {total}"
    pills = [f'<span class="pill accent">{hours_fmt(lesson["hours"])} study + practice</span>',
             f'<span class="pill">Module {mod["num"]} · {esc(mod["short"])}</span>',
             f'<span class="pill {"amber" if lesson["backfill"] else "green"}">{"Backfill" if lesson["backfill"] else "Phase " + str(PHASE_NO[lesson["phase"]])}</span>']
    if not is_review:
        pills.append('<span class="pill">17-step lesson</span>')
    objectives = (f'<div class="objectives"><h2>After this lesson you will be able to</h2><ul>{obj}</ul></div>' if obj else "")
    prereq_html = f'<p class="prereq-note"><strong>Before you start:</strong> {prereq}</p>' if prereq else ""
    header = (f'<header class="lesson-header"><p class="eyebrow"><span class="crumb"><a href="../index.html">Academy</a> / '
              f'<a href="index.html">Module {mod["num"]}</a></span><span>{num_label}</span></p>'
              f'<h1>{esc(lesson["title"])}</h1><p class="lede">{lede}</p><div class="meta-row">{"".join(pills)}</div>{objectives}{prereq_html}</header>')
    complete = (f'<div class="complete-bar"><div class="grow"><h3>Done with this lesson?</h3>'
                f'<p>Progress is saved in this browser only. Make sure you have run the exercise before ticking it off.</p></div>'
                f'<button class="btn complete primary" id="complete-btn" data-lesson="{lesson["id"]}" type="button">Mark this lesson complete</button></div>')
    main = f"<article>{header}{body}</article>{complete}{pager_html(lesson['id'], page_dir)}"
    html_out = shell(title=lesson["title"], page_dir=page_dir, body=main, sidebar=sidebar_for(mod, lesson["id"]), toc=True,
                     langs=ctx.langs, mermaid=ctx.has_mermaid, widgets=ctx.widgets > 0, description=lede and strip_tags(lede), widget_data=ctx.widget_data)
    write(lesson["path"], html_out)
    exercise = re.search(r'<section class="step" data-step="exercise".*?<h2[^>]*>(.*?)</h2>(.*?)</section>', body, flags=re.S)
    ex_summary = ""
    if exercise:
        first_p = re.search(r"<p>(.*?)</p>", exercise.group(2), flags=re.S)
        ex_summary = strip_tags(first_p.group(1)) if first_p else ""
    return dict(ctx=ctx, exercise_title=strip_tags(exercise.group(1)) if exercise else "", exercise_summary=ex_summary)



# ----------------------------------------------------------------------------- generated pages
TRACK_LABEL = {"core": "Essential", "working": "Working knowledge", "depth": "Specialist depth"}
TRACK_PILL = {"core": "green", "working": "accent", "depth": "amber"}


def unlocks(mid):
    return [m for m in MODS if mid in m["needs"]]


def mlabel(mid):
    return f'M{MOD[mid]["num"]}'


def short_label(m):
    return f'{m["num"]} · {m["short"]}'.replace("&", "and")


def ancestors(mid, seen=None):
    seen = set() if seen is None else seen
    for n in MOD[mid]["needs"]:
        if n not in seen:
            seen.add(n)
            ancestors(n, seen)
    return seen


def reduced_edges():
    """Direct-prerequisite edges with shortcuts removed (a -> b is dropped if b already reaches a through another prerequisite)."""
    edges = []
    for m in MODS:
        for a in m["needs"]:
            if not any(a in ancestors(x) for x in m["needs"] if x != a):
                edges.append((a, m["id"]))
    return edges


def prior_ticks(filename):
    p = ROOT / filename
    if not p.exists():
        return set()
    return set(re.findall(r"- \[[xX]\] .*?`([\w./-]+)`", p.read_text(encoding="utf-8")))


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def stage_hours(pid=None):
    return C.PROJECT_STAGE_HOURS * sum(1 for st in C.PROJECT_STAGES if pid is None or st[3] == pid)


def hours_total():
    return sum(l["hours"] for l in SEQ) + stage_hours()


def path_hours():
    """(build-path hours, backfill hours): lesson time plus Meridian stage time; backfill has no stages."""
    build = sum(l["hours"] for l in SEQ if not l["backfill"]) + stage_hours()
    return build, sum(l["hours"] for l in SEQ if l["backfill"])


def build_module_index(mod):
    page_dir = mod["slug"]
    segs = [s for s in SEGMENTS if s["mid"] == mod["id"]]
    lessons = [l for l in mod["lessons"] if l["kind"] == "lesson"]
    has_review = any(l["kind"] == "review" for l in mod["lessons"])
    ready = sum(1 for l in mod["lessons"] if l["ready"])
    total_h = sum(l["hours"] for l in mod["lessons"])
    rows, n = [], 0
    for l in mod["lessons"]:
        is_review = l["kind"] == "review"
        if not is_review:
            n += 1
        href = l["path"].split("/", 1)[1]
        title = f'<a href="{href}">{esc(l["title"])}</a>' if l["ready"] else esc(l["title"])
        chip = '<span class="chip ready">Written</span>' if l["ready"] else '<span class="chip planned">Planned</span>'
        when = '<span class="chip planned">Backfill</span>' if l["backfill"] else f'<span class="chip">Phase {PHASE_NO[l["phase"]]}</span>'
        rows.append(f'<tr data-lesson="{l["id"]}"><td class="num">{"★" if is_review else n}</td><td><strong>{title}</strong>'
                    f'<br><span style="color:var(--text-3);font-size:.86rem">{esc(l["covers"])}</span></td>'
                    f'<td class="num">{hours_fmt(l["hours"])}</td><td>{when}</td><td>{chip}</td></tr>')
    needs = "".join(f'<li><a href="../{MOD[x]["path"]}">Module {MOD[x]["num"]} · {esc(MOD[x]["short"])}</a></li>' for x in mod["needs"]) or "<li>Nothing: this is a starting point.</li>"
    opens = "".join(f'<li><a href="../{m["path"]}">Module {m["num"]} · {esc(m["short"])}</a></li>' for m in unlocks(mod["id"])) or "<li>Nothing further: this is the top of the stack.</li>"
    outcomes = "".join(f"<li>{esc(o)}</li>" for o in mod["outcomes"])
    stage_title, stage_text = mod["stage"]
    where = "".join(f'<li><strong>{"Backfill" if s["backfill"] else "Phase " + str(PHASE_NO[s["phase"]])}</strong> '
                    f'({len(s["lessons"])} lesson{"s" if len(s["lessons"]) != 1 else ""}, {hours_fmt(s["hours"])}): {code_md(s["why"])}</li>' for s in segs)
    split = len(segs) > 1
    where_intro = ("This module is <strong>split on purpose</strong>: its lessons are taught in different phases, each at the point where it is needed." if split
                   else "This whole module is taught in one place on the path.")
    review_sentence = " The last item is the module review: graded questions, debugging scenarios and design decisions." if has_review else ""
    first_phase = segs[0]["phase"]
    body = f"""<article>
<header class="lesson-header"><p class="eyebrow"><span class="crumb"><a href="../index.html">Academy</a> / Module {mod["num"]}</span><span>{"Backfill" if segs[0]["backfill"] and len(segs) == 1 else "starts in phase " + str(PHASE_NO[first_phase])}</span></p>
<h1>{esc(mod["title"])}</h1><p class="lede">{esc(mod["summary"])}</p>
<div class="meta-row"><span class="pill accent">{hours_fmt(total_h)} of lessons</span><span class="pill">{len(lessons)} lessons{" + review" if has_review else ""}</span>
<span class="pill {TRACK_PILL[mod["track"]]}">{TRACK_LABEL[mod["track"]]}</span>
<span class="pill {"green" if ready == len(mod["lessons"]) else "amber"}">{ready} of {len(mod["lessons"])} written</span></div>
<div class="objectives"><h2>What you will be able to do</h2><ul>{outcomes}</ul></div></header>
<section class="step" data-step="what" id="sec-project"><div class="step-head"><span class="step-chip">★</span><span class="step-label">Meridian project</span></div>
<h2 data-toc="Meridian stage">{esc(stage_title)}</h2><p>{esc(stage_text)}</p>
<p>See the whole journey on the <a href="../projects/meridian.html">Meridian project page</a>.</p></section>
<section class="step" data-step="how" id="sec-lessons"><div class="step-head"><span class="step-chip">1</span><span class="step-label">Lessons</span></div>
<h2 data-toc="Lessons">Lessons in this module</h2>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Lesson</th><th>Time</th><th>When</th><th>Status</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p>Every lesson follows the same 17 steps, from <em>What is it?</em> to <em>Senior engineer perspective</em>.{review_sentence} "Written" means the page exists. It does <strong>not</strong> mean you have finished it: tick a lesson complete only after you have read it and run its exercise.</p></section>
<section class="step" data-step="why" id="sec-deps"><div class="step-head"><span class="step-chip">2</span><span class="step-label">Where it sits</span></div>
<h2 data-toc="Where it sits">When you study this, and what it needs</h2>
<p>{where_intro}</p><ul>{where}</ul>
<div class="cols-2"><div class="card"><h4>Do these first</h4><ul>{needs}</ul></div><div class="card"><h4>This module unlocks</h4><ul>{opens}</ul></div></div></section>
</article>{pager_for_module(mod, page_dir)}"""
    write(mod["path"], shell(title=mod["title"], page_dir=page_dir, body=body, sidebar=sidebar_for(mod, ""), toc=True, description=mod["summary"]))


def pager_for_module(mod, page_dir):
    first = mod["lessons"][0]
    if first["ready"]:
        return f'<nav class="pager"><span></span><a class="next" href="{first["slug"]}.html"><span class="dir">Start the module</span><span class="ttl">{esc(first["title"])}</span></a></nav>'
    return ""


def phase_hours(phase):
    return sum(l["hours"] for l in SEQ if l["phase"] == phase["id"]) + stage_hours(phase["id"])


def phase_week_ranges(hpw):
    """(hours, first_week, last_week) per phase of the build path; the backfill phase has no calendar."""
    out, done = [], 0.0
    for p in C.PHASES:
        h = phase_hours(p)
        if p["id"] == C.BACKFILL_PHASE:
            out.append((h, None, None))
            continue
        first = math.floor(done / hpw) + 1
        done += h
        out.append((h, first, math.ceil(done / hpw)))
    return out


def dependency_mermaid():
    lines = ["flowchart TB"]
    for m in MODS:
        lines.append(f'  {m["id"]}["{short_label(m)}"]:::{m["track"]}')
    for a, b in reduced_edges():
        lines.append(f"  {a} --> {b}")
    lines += ["  classDef core stroke:#16a34a,stroke-width:2.5px", "  classDef working stroke:#4f46e5,stroke-width:2.5px", "  classDef depth stroke:#d97706,stroke-width:2.5px"]
    return "\n".join(lines)


def order_mermaid():
    """One node per phase, listing the modules (or parts of modules) it covers. A module that appears twice is split on purpose."""
    lines = ["flowchart TB"]
    for p in C.PHASES:
        segs = [s for s in SEGMENTS if s["phase"] == p["id"]]
        names = []
        for s in segs:
            m = MOD[s["mid"]]
            whole = len(s["lessons"]) == len([l for l in m["lessons"]])
            names.append(f'M{m["num"]} {m["short"]}' + ("" if whole else " (part)"))
        label = f'Phase {PHASE_NO[p["id"]]}: {p["name"]}<br/>' + "<br/>".join(names)
        lines.append(f'  {p["id"]}["{label}"]')
    ids = [p["id"] for p in C.PHASES if p["id"] != C.BACKFILL_PHASE]
    for a, c in zip(ids, ids[1:]):
        lines.append(f"  {a} --> {c}")
    lines.append(f'  {ids[-1]} -.->|"only when needed"| {C.BACKFILL_PHASE}')
    return "\n".join(lines)


def seg_modules(pid):
    """Module labels for a phase, with * where only part of the module is taught there."""
    out = []
    for s in SEGMENTS:
        if s["phase"] == pid:
            m = MOD[s["mid"]]
            out.append(mlabel(s["mid"]) + ("" if len(s["lessons"]) == len(m["lessons"]) else "*"))
    return ", ".join(out)


def cumulative_rows():
    """(label, cumulative hours) at the end of each build-path phase, including Meridian stage time."""
    rows, done = [], 0.0
    for p in C.PHASES:
        if p["id"] == C.BACKFILL_PHASE:
            continue
        done += phase_hours(p)
        rows.append((p, done))
    return rows


def weeks(h, hpw):
    return math.ceil(h / hpw)


def lesson_requires_rows():
    rows = []
    for lid, reqs in C.LESSON_REQUIRES.items():
        _, l = LESSON[lid]
        rows.append([f'<strong>{esc(l["title"])}</strong><br><span style="color:var(--text-3);font-size:.84rem">{lid} · phase {PHASE_NO[l["phase"]]}</span>',
                     "<br>".join(f'{esc(LESSON[r][1]["title"])} <span style="color:var(--text-3);font-size:.84rem">({r}, phase {PHASE_NO[LESSON[r][1]["phase"]]})</span>' for r in reqs)])
    return rows


def folder_tree():
    lines = ["ai-engineering-academy/",
             "  index.html                dashboard: roadmap, progress, modules, search",
             "  README.md  ROADMAP.md  PROGRESS.md  LEARNING_GUIDELINES.md",
             "  CONCEPT_DEPENDENCIES.md  GLOSSARY.md  PROJECT_TRACKER.md  INTERVIEW_TRACKER.md  LEARNING_NOTES.md",
             "  assets/                   css, js, vendored mermaid + highlight.js (works offline)"]
    for m in sorted(MODS, key=lambda x: x["slug"]):
        ready = sum(1 for l in m["lessons"] if l["ready"])
        lines.append(f'  {m["slug"] + "/":<34} module {m["num"]:<2} {m["short"]}  ({ready}/{len(m["lessons"])} written)')
    lines += ["  projects/                 Meridian, the running project, stage by stage",
              "  exercises/                every hands-on exercise in one place",
              "  interview-preparation/    questions by module and level; the seven roles compared",
              "  diagrams/                 the ten required diagrams, plus a gallery of every diagram",
              "  research-papers/          notes on papers you have read",
              "  datasets/                 small datasets used by the lessons",
              "  references/               the sources behind the claims, with the date each was checked",
              "  examples/                 runnable code the lessons quote",
              "  src/  tools/              lesson sources, curriculum.py, build.py, verify.py, AUTHORING.md"]
    return "\n".join(lines)


def html_table(headers, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<div class="table-wrap"><table{cls}><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


HARDWARE_ROWS = [
    ("Train small neural networks (a few million parameters)", "Yes", "A million fp32 parameters is 4 MB (1,000,000 × 4 bytes), so the weights are nowhere near 6 GB."),
    ("Fine-tune a small pretrained image model (ResNet-18 class)", "Yes, expected", "Weights of a network with around ten million parameters are tens of MB; activations grow with batch size. Module 7 counts the parameters and measures the memory instead of quoting them."),
    ("Run a 1 to 3 billion parameter language model, 4-bit", "Comfortably", "Weights about 0.5 byte per parameter: roughly 0.5 to 1.5 GB, plus KV cache."),
    ("Run a 7 to 8 billion parameter model, 4-bit", "Tight", "Weights alone about 3.5 to 4 GB; add KV cache and runtime overhead and little of 6 GB remains. Short contexts only. Measure it in Module 0."),
    ("Run a 7 billion parameter model at 16-bit", "No", "7 billion × 2 bytes = 14 GB, more than twice your VRAM."),
    ("QLoRA fine-tune a small (1 to 3 billion) model", "Plausible", "4-bit frozen base plus small trainable adapters. To be confirmed in Module 12 with a real run."),
    ("QLoRA fine-tune a 7 billion parameter model", "Probably not", "Base weights, optimiser state, activations and sequence length compete for 6 GB. Use a rented GPU."),
    ("Train a foundation model", "No", "Not on any laptop. You learn how it is done in Module 21; you do not do it."),
]


def build_roadmap():
    hpw = 10
    cum = cumulative_rows()
    core_h = next(h for p, h in cum if p["id"] == C.CORE_PHASES[-1])
    ship_h = next(h for p, h in cum if p["id"] == "p6")
    path_h = cum[-1][1]
    backfill_h = sum(l["hours"] for l in SEQ if l["backfill"])
    n_path = sum(1 for l in SEQ if not l["backfill"])
    n_back = sum(1 for l in SEQ if l["backfill"])
    ranges = phase_week_ranges(hpw)
    phase_rows = []
    for i, (p, (h, w0, w1)) in enumerate(zip(C.PHASES, ranges), 1):
        n = sum(1 for l in SEQ if l["phase"] == p["id"])
        when = f"weeks {w0} to {w1}" if w0 else "when needed"
        phase_rows.append([f"<strong>{i}. {esc(p['name'])}</strong>", seg_modules(p["id"]), f"{n}", f"{h:g} h", when, esc(p["milestone"])])
    order_rows = []
    for i, s in enumerate(SEGMENTS, 1):
        m = MOD[s["mid"]]
        whole = len(s["lessons"]) == len(m["lessons"])
        part = "" if whole else f' <span class="chip">{len(s["lessons"])} of {len(m["lessons"])} lessons</span>'
        order_rows.append([str(i), f'Phase {PHASE_NO[s["phase"]]}', f'<strong>{mlabel(s["mid"])}</strong> {esc(m["title"])}{part}', hours_fmt(s["hours"]), code_md(s["why"])])
    prereq_rows = []
    for what, why, where in C.MISSING_PREREQS:
        _, l = LESSON[where]
        link = f'<a href="{l["path"]}">{esc(l["title"])}</a>' if l["ready"] else esc(l["title"])
        prereq_rows.append([esc(what), esc(why), link])
    ev_rows = [[esc(a), esc(b), esc(c)] for a, b, c in C.ESSENTIAL_VS_RESEARCH]
    role_rows = [[f"<strong>{esc(r[0])}</strong>", esc(r[1]), esc(r[2]), esc(r[3])] for r in C.ROLES]
    diag_rows = []
    for letter, name, lid in C.MANDATORY_DIAGRAMS:
        _, l = LESSON[lid]
        link = f'<a href="{l["path"]}">{esc(l["title"])}</a>' if l["ready"] else f'{esc(l["title"])} <span class="chip planned">planned</span>'
        diag_rows.append([f"<strong>{letter}</strong>", esc(name), f'phase {PHASE_NO[l["phase"]]}' if not l["backfill"] else "backfill", link])
    stage_rows = [[str(n), f"<strong>{esc(t)}</strong>", mlabel(mid), f"phase {PHASE_NO[ph]}", esc(d)] for n, t, mid, ph, d in C.PROJECT_STAGES]
    hw_rows = [[esc(a), f"<strong>{esc(b)}</strong>", esc(c)] for a, b, c in HARDWARE_ROWS]
    status_rows = [[mlabel(m["id"]), esc(m["short"]), f'{sum(1 for l in m["lessons"] if l["ready"])}/{len(m["lessons"])}',
                    f'{sum(l["hours"] for l in m["lessons"]):g} h', TRACK_LABEL[m["track"]]] for m in sorted(MODS, key=lambda x: x["num"])]
    time_rows = [[f"End of phase {PHASE_NO[p['id']]}: {esc(p['name'])}", f"{h:g} h", f"{weeks(h, 20)}", f"<strong>{weeks(h, 10)}</strong>", f"{weeks(h, 5)}"] for p, h in cum]
    time_rows.append(["Backfill (all of phase 9), if you do it", f"+{backfill_h:g} h", f"+{weeks(backfill_h, 20)}", f"+{weeks(backfill_h, 10)}", f"+{weeks(backfill_h, 5)}"])
    chains = "<ul>" + "".join(f"<li><strong>{esc(n)}:</strong> {esc(c)}</li>" for n, c in C.CHAINS) + "</ul>"
    n_lessons = len(SEQ)
    body = f"""<section class="hero" style="padding-top:56px"><div class="hero-in"><p class="eyebrow">Roadmap · build-first path</p><h1>Build with LLMs first, <em>look inside them later</em></h1>
<p class="lede">{len(MODS)} modules, {n_lessons} lessons and reviews, one evolving project. You reach a working LLM application in the first ten weeks or so, a cited RAG service by about week {weeks(next(h for p, h in cum if p['id'] == 'p3'), hpw)}, and the five-phase core (RAG service, agent, MCP, evaluation) by about week {weeks(core_h, hpw)} at {hpw} hours a week. The theory (calculus, how models learn, the transformer) comes after you have used what it explains. Hours are my planning estimates, not measurements.</p></div></section>
<div class="wide">
<h2 class="section-title page-h2" id="map">1 · The map: nine phases</h2>
<p class="section-sub">Phases 1 to 5 are the <strong>build-first core</strong>. Phases 6 to 8 finish the path. Phase 9 is <strong>backfill</strong>: still in the academy, off the path, picked up when a job or curiosity needs it. A * after a module means only part of it is taught in that phase. Each phase ends with a milestone you can demonstrate.</p>
{html_table(["Phase", "Modules", "Lessons", "Effort", f"At {hpw} h/week", "Milestone"], phase_rows)}
<h2 class="section-title page-h2" id="order">2 · The order, and why</h2>
<p class="section-sub">One row per stretch of study. Modules are numbered as in your brief and the numbers never change; the order is not the numbering. Several modules are split across phases on purpose.</p>
<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span><div class="mermaid" data-src="{esc(order_mermaid())}" role="img" aria-label="The nine phases in order, with the modules each covers"></div></div>
<figcaption><strong>The path.</strong> Solid arrows are the study order. The dotted arrow to backfill means "only when needed". The same module can appear in two phases: Module 9 (transformers) is taught in two halves, the half you need to <em>use</em> an LLM in phase 2 and the half that looks <em>inside</em> it in phase 7.</figcaption></figure>
{html_table(["#", "When", "Module", "Time", "Why here"], order_rows)}
<h2 class="section-title page-h2" id="deps">3 · Dependencies, and what your brief was missing</h2>
<p class="section-sub">Moving theory later is only safe if no lesson uses an idea before it is taught. This page lists every place a lesson depends on a lesson in <em>another</em> module, and the build refuses to run if the path order breaks one.</p>
{chains}
<h3 class="page-h3" id="requires">Cross-module requirements the build checks</h3>
{html_table(["Lesson", "Needs first"], lesson_requires_rows())}
<p>Module-level prerequisites (what a module's <em>first</em> lesson needs) are on each module page and in <code>CONCEPT_DEPENDENCIES.md</code>. Two lessons are deliberately written to stand on less than their module normally assumes: <em>Evaluating models</em> (Module 5) needs only Lesson 1, and the Module 9 lessons in phase 2 must not use attention or neural-network ideas. Those are constraints on the lesson author, recorded here so they are not forgotten.</p>
<h3 class="page-h3" id="gaps">Concepts the brief did not list but later lessons need</h3>
{html_table(["Missing concept", "Why it is needed", "Where it is taught"], prereq_rows)}
<h2 class="section-title page-h2" id="tracks">4 · Essential for an AI engineer versus a researcher</h2>
<p class="section-sub">The same topic goes to different depth depending on the job. "Essential" is the depth this academy teaches you to; the right column is where a research or infrastructure role goes further.</p>
{html_table(["Topic", "AI engineer: how deep", "Researcher or infrastructure engineer: how deep"], ev_rows)}
<h3 class="page-h3" id="roles">The seven roles</h3>
{html_table(["Role", "What they do", "Skills that matter most", "Career progression"], role_rows)}
<h2 class="section-title page-h2" id="hardware">5 · Your hardware: what is realistic</h2>
<p class="section-sub">Intel i7-12650HX, 16 GB RAM, RTX 4050 with 6 GB VRAM, Windows 11. The sizes below are arithmetic (parameters × bytes per parameter), not benchmarks. Module 0 teaches you to run the arithmetic yourself and then to measure.</p>
{html_table(["Experiment", "Fits?", "Why"], hw_rows)}
<h2 class="section-title page-h2" id="structure">6 · Folder and documentation structure</h2>
<p class="section-sub">One folder per module, one HTML file per lesson. Open <code>index.html</code> in a browser: no server is needed.</p>
<div class="tree">{esc(folder_tree())}</div>
<h2 class="section-title page-h2" id="timeline">7 · Timeline, honestly</h2>
<p class="section-sub">Cumulative hours, including {C.PROJECT_STAGE_HOURS:g} hours for each Meridian stage built so far. These are planning estimates: I set each lesson to 2 or 3 hours by judgement and nobody has timed them. Time yourself on the first two lessons and rescale.</p>
{html_table(["Milestone", "Cumulative", "Weeks at 20 h", "Weeks at 10 h", "Weeks at 5 h"], time_rows)}
<p>An earlier version of this plan promised about 30 weeks for the build-first path. That figure summed whole application modules only and left out the statistics, evaluation metrics and Meridian project time that the application phases actually need. The real core (phases 1 to 5) is {core_h:g} hours; with deployment and the ecosystem (phase 6) it is {ship_h:g} hours.</p>
<h2 class="section-title page-h2" id="project">8 · Meridian: the project that grows with you</h2>
<p class="section-sub">{esc(C.PROJECT["tagline"])} Eighteen stages. The stage numbers are fixed; the phase says when you build each. Stages 2 to 5 (the classical and neural models) come late, in phase 7, because you now build the LLM stages first.</p>
{html_table(["#", "Stage", "Module", "Built in", "What you build"], stage_rows)}
<h2 class="section-title page-h2" id="diagrams">9 · The ten required diagrams</h2>
<p class="section-sub">Each is drawn in the lesson where its subject is taught, and collected on the <a href="diagrams/index.html">diagrams page</a>.</p>
{html_table(["", "Diagram", "When", "Lesson"], diag_rows)}
<h2 class="section-title page-h2" id="status">10 · Content status</h2>
{html_table(["Module", "Name", "Lessons written", "Study time", "Track"], status_rows)}
</div>"""
    write("roadmap.html", shell(title="Learning roadmap", page_dir="", body=f"<div>{body}</div>", active="road", mermaid=True, description="The build-first AI engineering learning roadmap"))

    md = ["# AI Engineering Academy: learning roadmap (build-first path)\n",
          f"{len(MODS)} modules · {n_lessons} lessons and reviews. **Build path:** {n_path} lessons, about {path_h:g} hours with Meridian stage time (phases 1 to 8). **Backfill:** {n_back} lessons, {backfill_h:g} hours (phase 9). "
          "Hours are planning estimates, not measurements. Open `roadmap.html` for the diagrams.\n",
          "The order is **build first, look inside later**: phases 1 to 5 reach a RAG service, an agent, MCP and an evaluation suite; the theory (calculus, how models learn, the transformer) comes in phase 7, after you have used what it explains.\n",
          "## Phases and milestones\n", "A * after a module means only part of it is taught in that phase.\n", "| Phase | Modules | Lessons | Effort | At 10 h/week | Milestone |", "|---|---|---|---|---|---|"]
    for i, (p, (h, w0, w1)) in enumerate(zip(C.PHASES, ranges), 1):
        n = sum(1 for l in SEQ if l["phase"] == p["id"])
        md.append(f'| {i}. {p["name"]} | {seg_modules(p["id"])} | {n} | {h:g} h | {f"weeks {w0}-{w1}" if w0 else "when needed"} | {p["milestone"]} |')
    md += ["", "## Timeline, honestly\n", "| Milestone | Cumulative hours | Weeks at 10 h/week |", "|---|---|---|"]
    for p, h in cum:
        md.append(f"| End of phase {PHASE_NO[p['id']]}: {p['name']} | {h:g} | {weeks(h, 10)} |")
    md += ["", f"The earlier promise of about 30 weeks summed whole application modules only. It left out the statistics, evaluation metrics and Meridian stage time the application phases need. The real core is {core_h:g} hours.\n",
           "## The order, and why\n", "| # | When | Module | Time | Why here |", "|---|---|---|---|---|"]
    for i, s in enumerate(SEGMENTS, 1):
        m = MOD[s["mid"]]
        part = "" if len(s["lessons"]) == len(m["lessons"]) else f' ({len(s["lessons"])} of {len(m["lessons"])} lessons)'
        md.append(f'| {i} | {"Backfill" if s["backfill"] else "Phase " + str(PHASE_NO[s["phase"]])} | {mlabel(s["mid"])} {m["title"]}{part} | {hours_fmt(s["hours"])} | {s["why"]} |')
    md += ["", "## Cross-module lesson requirements (checked by the build)\n", "| Lesson | Needs first |", "|---|---|"]
    for lid, reqs in C.LESSON_REQUIRES.items():
        md.append(f"| `{lid}` | {', '.join('`' + r + '`' for r in reqs)} |")
    md += ["", "## Concepts the brief did not list but later lessons need\n", "| Missing concept | Why it is needed | Taught in |", "|---|---|---|"]
    for what, why, where in C.MISSING_PREREQS:
        md.append(f"| {what} | {why} | `{where}` |")
    md += ["", "## Essential for an AI engineer versus a researcher\n", "| Topic | AI engineer | Researcher or infrastructure engineer |", "|---|---|---|"]
    for a, b2, c in C.ESSENTIAL_VS_RESEARCH:
        md.append(f"| {a} | {b2} | {c} |")
    md += ["", "## The seven roles\n", "| Role | What they do | Skills | Progression |", "|---|---|---|---|"]
    for r in C.ROLES:
        md.append(f"| **{r[0]}** | {r[1]} | {r[2]} | {r[3]} |")
    md += ["", "## Your hardware (RTX 4050, 6 GB VRAM)\n", "Arithmetic, not benchmarks. Module 0 teaches you to measure.\n", "| Experiment | Fits? | Why |", "|---|---|---|"]
    for a, b2, c in HARDWARE_ROWS:
        md.append(f"| {a} | {b2} | {c} |")
    md += ["", "## Meridian stages\n", "| # | Stage | Module | Built in | What you build |", "|---|---|---|---|---|"]
    for n, t, mid, ph, d in C.PROJECT_STAGES:
        md.append(f"| {n} | {t} | {mlabel(mid)} | phase {PHASE_NO[ph]} | {d} |")
    md += ["", "## Folder structure\n", "```", folder_tree(), "```", ""]
    write("ROADMAP.md", "\n".join(md))


def checklist(items):
    """items: (tracking_id, label, note). The id is what the browser dashboard stores."""
    return "".join(f'<label class="check"><input type="checkbox" data-track="{i}"><span>{esc(t)}<small>{esc(n)}</small></span></label>' for i, t, n in items)


def build_dashboard():
    total = sum(len(m["lessons"]) for m in MODS)
    ready = sum(1 for m in MODS for l in m["lessons"] if l["ready"])
    back_h = sum(l["hours"] for l in SEQ if l["backfill"])
    path_h = hours_total() - back_h
    phases_html = []
    for i, p in enumerate(C.PHASES, 1):
        cards = []
        for s in [x for x in SEGMENTS if x["phase"] == p["id"]]:
            m = MOD[s["mid"]]
            lids = [l["id"] for l in s["lessons"]]
            r = sum(1 for l in s["lessons"] if l["ready"])
            part = "" if len(s["lessons"]) == len(m["lessons"]) else f' <span style="color:var(--text-3);font-weight:500;font-size:.8em">(part: {len(s["lessons"])} of {len(m["lessons"])} lessons)</span>'
            chip = f'<span class="chip ready">{r}/{len(s["lessons"])} written</span>' if r else '<span class="chip planned">Planned</span>'
            href = next((l["path"] for l in s["lessons"] if l["ready"]), m["path"])
            cards.append(f'<a class="module-card {"" if r else "planned"}" style="--c:var(--c-{m["color"]})" href="{m["path"]}" data-module-card="{s["mid"]}-{p["id"]}" data-lessons="{" ".join(lids)}">'
                         f'<div class="mc-top"><span class="mc-num">{m["num"]}</span><h4>{esc(m["title"])}{part}</h4></div><p>{esc(s["why"])}</p>'
                         f'<div class="bar"><span></span></div><div class="mc-foot">{chip}<span class="chip">{hours_fmt(s["hours"])}</span>'
                         f'<span class="chip">{TRACK_LABEL[m["track"]]}</span><span class="chip mc-progress">0 / {len(s["lessons"])} done</span></div></a>')
        core = p["id"] in C.CORE_PHASES
        tag = '<span class="chip ready">core</span>' if core else ('<span class="chip planned">backfill</span>' if p["id"] == C.BACKFILL_PHASE else '<span class="chip">path</span>')
        phases_html.append(f'<div class="phase"><div class="phase-head"><h3>Phase {i} · {esc(p["name"])} {tag}</h3><span>{esc(p["blurb"])}</span></div>'
                           f'<p style="margin:.2rem 0 .8rem;font-size:.88rem;color:var(--text-3)"><strong>Milestone:</strong> {esc(p["milestone"])}</p><div class="module-grid">{"".join(cards)}</div></div>')
    method = "".join(f'<div style="--c:var(--c-{c})"><b>{i}</b>{label}</div>' for i, ((_, label), c) in enumerate(
        zip(STEPS, ["blue", "amber", "teal", "violet", "teal", "pink", "green", "blue", "slate", "slate", "red", "violet", "amber", "amber", "violet", "green", "pink"]), 1))
    first = next((l for l in SEQ if l["ready"]), None)
    start_href = first["path"] if first else "roadmap.html"
    proj_items = [(f"project/s{n}", f"{n} · {t}", f"Phase {PHASE_NO[ph]} · module {MOD[mid]['num']}") for n, t, mid, ph, _ in C.PROJECT_STAGES]
    int_items = [(f"interview/{slugify(a)}", a, "") for a in C.INTERVIEW_AREAS]
    body = f"""<div data-dashboard>
<section class="hero"><div class="hero-in"><p class="eyebrow">{esc(C.COURSE["name"])}</p>
<h1>Learn how AI systems work, then <em>build and run them</em>.</h1>
<p class="lede">{esc(C.COURSE["tagline"])} Every topic explains <strong>why</strong> before <strong>how</strong>, builds the idea by hand before reaching for a framework, and ends with what a senior engineer would worry about. One project, {esc(C.PROJECT["name"])}, grows with you.</p>
<div class="hero-actions"><a class="btn primary lg" href="{start_href}">Start with Module 1</a><a class="btn lg" href="roadmap.html">See the roadmap</a><a class="btn lg" href="projects/meridian.html">Meet Meridian</a></div>
<div class="continue" id="continue-box"><div class="grow"><small class="cont-mod"></small><strong class="cont-title"></strong></div><a class="btn primary" href="#">Continue</a></div></div></section>
<div class="wide">
<div class="stats"><div class="stat"><div class="v" id="stat-done">0 / {total}</div><div class="k">lessons you have completed</div><div class="bar" style="margin-top:10px"><span id="overall-bar"></span></div></div>
<div class="stat"><div class="v" id="stat-ready">{ready} / {total}</div><div class="k">lessons written so far</div></div>
<div class="stat"><div class="v" id="stat-hours">0 h</div><div class="k">study time completed (of ~{path_h:g} h on the path, +{back_h:g} h backfill; estimates)</div></div>
<div class="stat"><div class="v" id="stat-proj">0 / {len(C.PROJECT_STAGES)}</div><div class="k">Meridian stages built</div></div></div>
<h2 class="section-title">How every lesson is taught</h2>
<p class="section-sub">Seventeen steps, in the same order, every time. A lesson counts as <em>complete</em> only when you tick it, after reading it and doing its exercise.</p>
<div class="method">{method}</div>
<h2 class="section-title">The path: build first, look inside later</h2>
<p class="section-sub">Phases 1 to 5 are the core: by the end you have a RAG service, an agent, an MCP server and an evaluation suite. The theory comes in phase 7, after you have used what it explains. Phase 9 is backfill, off the path until a job or curiosity needs it. Module numbers match your brief; a module can appear in two phases. Press <kbd>/</kbd> anywhere to search.</p>
{"".join(phases_html)}
<h2 class="section-title">Meridian: project progress</h2>
<p class="section-sub">Tick a stage when it works on your machine, not when the lesson is written.</p>
<div class="checklist cols-2">{checklist(proj_items)}</div>
<h2 class="section-title">Interview preparation</h2>
<p class="section-sub">Tick an area when you can answer its questions aloud without notes. <a href="interview-preparation/index.html">Questions and the seven roles</a>.</p>
<div class="checklist cols-3">{checklist(int_items)}</div>
<h2 class="section-title">Latest AI developments</h2>
<div class="callout note"><p class="callout-title">Not written yet, on purpose</p><p><a href="{MOD["m19"]["path"]}">Module 19</a> is researched from primary sources (official documentation, model cards, papers) on the day you reach it, with dates and links, so that it never repeats an out-of-date or invented claim. Until then it is empty rather than wrong. The <a href="references/index.html">sources page</a> lists the sources checked so far.</p></div>
<p class="footer" style="margin-top:3rem">Progress is stored in this browser (localStorage). Nothing leaves your machine. Markdown trackers (<code>PROGRESS.md</code>, <code>PROJECT_TRACKER.md</code>, <code>INTERVIEW_TRACKER.md</code>) are the durable copy.</p></div></div>"""
    write("index.html", shell(title="Dashboard", page_dir="", body=body, active="dash", description="AI Engineering Academy learning dashboard"))


def build_curriculum_js():
    import json
    mods = []
    for m in MODS:
        mods.append(dict(id=m["id"], num=m["num"], slug=m["slug"], title=m["title"], short=m["short"], color=m["color"],
                         lessons=[dict(id=l["id"], title=l["title"], href=l["path"], covers=l["covers"], hours=l["hours"], ready=l["ready"], phase=l["phase"], backfill=l["backfill"]) for l in m["lessons"]]))
    data = dict(modules=mods, sequence=[l["id"] for l in SEQ], backfillPhase=C.BACKFILL_PHASE,
                phases=[dict(id=p["id"], name=p["name"]) for p in C.PHASES],
                projectStages=[f"project/s{n}" for n, *_ in C.PROJECT_STAGES])
    write("assets/js/curriculum.js", "/* generated by tools/build.py: do not edit */\nwindow.ACADEMY = " + json.dumps(data, indent=1) + ";\n")


GENERIC_DIRS = (("projects", "proj"), ("references", "ref"))


def build_generic_pages():
    pages = []
    for sdir, active in GENERIC_DIRS:
        for f in sorted((SRC / sdir).glob("*.html")) if (SRC / sdir).exists() else []:
            where = f"src/{sdir}/{f.name}"
            ctx = Ctx(where, sdir)
            text = f.read_text(encoding="utf-8")
            head = re.search(r"<page\b([^>]*?)/>", text, flags=re.S)
            if not head:
                err(where, 'missing <page title=".." lede=".."/>')
                continue
            a = attrs_of(head.group(1))
            text = text.replace(head.group(0), "")
            if "<stagetable/>" in text:
                rows = [[str(n), f"<strong>{esc(t)}</strong>", f'Phase&nbsp;{PHASE_NO[ph]}', f'Module&nbsp;{MOD[mid]["num"]}', esc(d)] for n, t, mid, ph, d in C.PROJECT_STAGES]
                text = text.replace("<stagetable/>", html_table(["#", "Stage", "Built in", "Module", "What you build"], rows))
            text = expand_inline_tags(text, ctx)
            text = expand_secs(text, ctx)
            text = resolve_lesson_links(text, ctx)
            check_leftovers(text, ctx)
            body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow"><span class="crumb"><a href="../index.html">Academy</a> / {sdir.title()}</span></p>'
                    f'<h1>{code_md(a.get("title", ""))}</h1><p class="lede">{code_md(a.get("lede", ""))}</p></header>{text}</div>')
            out = f"{sdir}/{f.name}"
            write(out, shell(title=a.get("title", ""), page_dir=sdir, body=body, active=active, langs=ctx.langs, mermaid=ctx.has_mermaid, widgets=ctx.widgets > 0, description=a.get("lede", ""), widget_data=ctx.widget_data))
            pages.append(out)
    return pages


def build_index_pages(lesson_info):
    rows = []
    for l in SEQ:
        m = LESSON[l["id"]][0]
        mid = m["id"]
        if True:
            info = lesson_info.get(l["id"])
            if info and info["exercise_title"]:
                rows.append(f'<tr><td>{mlabel(mid)}</td><td><a href="../{l["path"]}#step-exercise"><strong>{esc(info["exercise_title"])}</strong></a>'
                            f'<br><span style="color:var(--text-3);font-size:.88rem">{esc(l["title"])}</span></td><td>{esc(info["exercise_summary"][:260])}</td></tr>')
    ex_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Exercises</p><h1>Every hands-on exercise</h1>'
               f'<p class="lede">Reading builds recognition; only doing builds skill. One exercise per lesson, collected here in study order. {len(rows)} available so far.</p></header>'
               f'<div class="table-wrap"><table><thead><tr><th>Module</th><th>Exercise</th><th>The task</th></tr></thead><tbody>{"".join(rows) or "<tr><td colspan=3>No lessons written yet.</td></tr>"}</tbody></table></div></div>')
    write("exercises/index.html", shell(title="Exercises", page_dir="exercises", body=ex_body, active="ex"))

    figs, count, by_lesson = [], 0, {}
    for l in SEQ:
        if True:
            info = lesson_info.get(l["id"])
            if not info:
                continue
            by_lesson[l["id"]] = len(info["ctx"].diagrams) + len(info["ctx"].svgs) + len(info["ctx"].imgs)
            for title, cap, src, alt in info["ctx"].imgs:
                count += 1
                figs.append(f'<figure class="diagram"><div class="diagram-body"><img src="../{src}" alt="{esc(alt)}" loading="lazy"></div>'
                            f'<figcaption><strong>{code_md(title)}.</strong> {code_md(cap)} <a href="../{l["path"]}">From: {esc(l["title"])}</a></figcaption></figure>')
            for title, cap, svg in info["ctx"].svgs:
                count += 1
                figs.append(f'<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span>{svg}</div>'
                            f'<figcaption><strong>{code_md(title)}.</strong> {code_md(cap)} <a href="../{l["path"]}">From: {esc(l["title"])}</a></figcaption></figure>')
            for title, cap, src in info["ctx"].diagrams:
                count += 1
                figs.append(f'<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span><div class="mermaid" data-src="{esc(src)}" role="img" aria-label="{esc(title)}"></div></div>'
                            f'<figcaption><strong>{code_md(title)}.</strong> {code_md(cap)} <a href="../{l["path"]}">From: {esc(l["title"])}</a></figcaption></figure>')
    req_rows = []
    for letter, name, lid in C.MANDATORY_DIAGRAMS:
        _, l = LESSON[lid]
        where = f'<a href="../{l["path"]}">{esc(l["title"])}</a>' if l["ready"] else f'{esc(l["title"])} <span class="chip planned">planned</span>'
        req_rows.append(f"<tr><td><strong>{letter}</strong></td><td>{esc(name)}</td><td>{'backfill' if l['backfill'] else 'phase ' + str(PHASE_NO[l['phase']])}</td><td>{where}</td></tr>")
    dia_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Diagram gallery</p><h1>The diagrams of the academy</h1>'
                f'<p class="lede">Ten diagrams are required by the brief; each is drawn in the lesson where its subject is taught. {count} diagram{"s" if count != 1 else ""} written so far. Click a diagram to zoom.</p></header>'
                f'<h2 class="page-h2" id="required">The ten required diagrams</h2><div class="table-wrap"><table><thead><tr><th></th><th>Diagram</th><th>When</th><th>Lesson</th></tr></thead><tbody>{"".join(req_rows)}</tbody></table></div>'
                f'<h2 class="page-h2" id="gallery">Gallery</h2>{"".join(figs) or "<p>No diagrams yet.</p>"}</div>')
    write("diagrams/index.html", shell(title="Diagram gallery", page_dir="diagrams", body=dia_body, active="dia", mermaid=True))

    cards = []
    for mid in MODORDER:
        m = MOD[mid]
        n_lesson_q = sum(sum(lesson_info[l["id"]]["ctx"].qas.values()) for l in m["lessons"] if l["id"] in lesson_info and l["kind"] == "lesson")
        rev = m["lessons"][-1] if m["lessons"][-1]["kind"] == "review" else None
        if rev:
            info = lesson_info.get(rev["id"])
            n_rev_q = sum(info["ctx"].qas.values()) if info else 0
            link = f'<a href="../{rev["path"]}">Module review &amp; interview questions</a>' if rev["ready"] else "Module review: planned"
            chip = '<span class="chip ready">Ready</span>' if rev["ready"] else '<span class="chip planned">Planned</span>'
            extra = f'<span class="chip">{n_rev_q} review questions</span>'
        else:
            link, chip, extra = "Questions are inside each lesson (step 15).", '<span class="chip planned">In lessons</span>', ""
        cards.append(f'<div class="module-card" style="--c:var(--c-{m["color"]})"><div class="mc-top"><span class="mc-num">{m["num"]}</span><h4>{esc(m["title"])}</h4></div>'
                     f'<p>{link}</p><div class="mc-foot">{chip}{extra}<span class="chip">{n_lesson_q} in lessons</span></div></div>')
    role_rows = "".join(f"<tr><td><strong>{esc(r[0])}</strong></td><td>{esc(r[1])}</td><td>{esc(r[2])}</td><td>{esc(r[3])}</td></tr>" for r in C.ROLES)
    areas = "".join(f"<li>{esc(a)}</li>" for a in C.INTERVIEW_AREAS)
    int_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Interview preparation</p><h1>Interview &amp; career preparation</h1>'
                f'<p class="lede">Every lesson ends with fundamental, intermediate and advanced questions, and the answers explain the reasoning so that you can handle a variation you have never seen. Module reviews add debugging and design scenarios.</p></header>'
                f'<h2 class="page-h2" id="areas">What the preparation covers</h2><ul class="cols-list">{areas}</ul>'
                f'<h2 class="page-h2" id="roles">Seven roles that are often confused</h2><div class="table-wrap"><table><thead><tr><th>Role</th><th>What they do</th><th>Skills that matter most</th><th>Career progression</th></tr></thead><tbody>{role_rows}</tbody></table></div>'
                f'<h2 class="page-h2" id="modules">By module</h2><div class="module-grid">{"".join(cards)}</div></div>')
    write("interview-preparation/index.html", shell(title="Interview preparation", page_dir="interview-preparation", body=int_body, active="int"))


def build_markdown_files():
    total = sum(len(m["lessons"]) for m in MODS)
    ready = sum(1 for m in MODS for l in m["lessons"] if l["ready"])
    readme = f"""# {C.COURSE["name"]}

{C.COURSE["tagline"]} A self-paced course that starts from "what is a model?" and ends with deploying and operating AI systems, taught through one evolving project, **{C.PROJECT["name"]}**: {C.PROJECT["tagline"]}

## Start here

```bash
open index.html            # macOS;  on Windows:  start index.html
```

No server and no internet connection are needed; diagrams and code highlighting are vendored under `assets/`.

- `index.html`: dashboard with progress, every module, project and interview trackers, and search (press `/`).
- `roadmap.html` / `ROADMAP.md`: the build-first plan, the order and why, cross-module dependencies, what is essential versus research, the seven AI roles, and what your hardware can do.
- `projects/meridian.html`: the running project.
- `references/index.html`: the sources behind the claims, with the date each was checked.

## How a lesson is taught

Every lesson has the same 17 steps: {" → ".join(label for _, label in STEPS)}.

Lessons are *written* on request, one at a time, so that each is verified (code run, sources checked) before the next. "Written" does not mean "learned": a lesson is complete only when you tick it after doing its exercise.

## Status

{ready} of {total} lessons written. See `PROGRESS.md`.

## Running the code examples

{C.README_RUN}

## Maintaining the academy

```bash
python3 tools/build.py        # regenerate pages and trackers from tools/curriculum.py and src/, run validation
python3 tools/verify.py       # open every page in headless Chrome or Edge: diagrams render, no script errors
python tools/capture.py --check   # re-run every example script and compare with the output the lessons quote
```

Lesson authoring format: `tools/AUTHORING.md`. Your ticks in the Markdown trackers survive rebuilds.

## Layout

```
{folder_tree()}
```
"""
    write("README.md", readme)

    # ---- PROGRESS.md: regenerate, preserve the learner's ticks
    ticked = prior_ticks("PROGRESS.md")
    done_n = sum(1 for m in MODS for l in m["lessons"] if l["id"] in ticked)
    nxt = next((l for l in SEQ if l["ready"] and l["id"] not in ticked), None)
    waiting = [l for l in SEQ if l["ready"] and l["id"] not in ticked]
    out = ["# Learning progress tracker\n",
           "**Written** means the lesson page exists. **Complete** means *you* ticked it after reading it and doing its exercise. "
           "Ticks (`[x]`) are preserved across rebuilds, so edit them freely. The browser dashboard keeps its own copy in localStorage; this file is the durable one.\n",
           "## Where you are\n",
           f"- Lessons written: **{ready} / {total}**",
           f"- Lessons you have completed: **{done_n} / {total}**",
           f"- Next lesson: {('**' + nxt['title'] + '** (`' + nxt['id'] + '`, ' + hours_fmt(nxt['hours']) + ')') if nxt else 'none written yet'}",
           f"- Written but not yet completed: {len(waiting)}",
           "- What you learned, what to revise, and gaps found: see `LEARNING_NOTES.md`.\n"]
    for pi, p in enumerate(C.PHASES, 1):
        tag = " (backfill: off the path until needed)" if p["id"] == C.BACKFILL_PHASE else (" (core)" if p["id"] in C.CORE_PHASES else "")
        out.append(f"## Phase {pi}: {p['name']}{tag}\n\n> Milestone: {p['milestone']}\n")
        for s in [x for x in SEGMENTS if x["phase"] == p["id"]]:
            m = MOD[s["mid"]]
            part = "" if len(s["lessons"]) == len(m["lessons"]) else f" (part: {len(s['lessons'])} of {len(m['lessons'])} lessons)"
            out.append(f"### Module {m['num']}: {m['title']}{part}\n")
            for l in s["lessons"]:
                box = "x" if l["id"] in ticked else " "
                status = "written" if l["ready"] else "planned"
                out.append(f"- [{box}] {l['title']} · {hours_fmt(l['hours'])} · {status} `{l['id']}`")
            out.append("")
    write("PROGRESS.md", "\n".join(out) + "\n")

    # ---- PROJECT_TRACKER.md
    pt = prior_ticks("PROJECT_TRACKER.md")
    built = sum(1 for st in C.PROJECT_STAGES if f"project/s{st[0]}" in pt)
    lines = [f"# Meridian project tracker\n", f"{C.PROJECT['name']}: {C.PROJECT['tagline']}\n",
             "Tick a stage only when it runs on your machine and you can explain its architecture. Ticks survive rebuilds.\n",
             f"Stages built: **{built} / {len(C.PROJECT_STAGES)}**\n"]
    for n, t, mid, ph, d in C.PROJECT_STAGES:
        lines.append(f"- [{'x' if f'project/s{n}' in pt else ' '}] Stage {n}: {t} · phase {PHASE_NO[ph]}, module {MOD[mid]['num']} · {d} `project/s{n}`")
    lines += ["", "## For every stage, record", "", "- What we are building, and why we need it", "- Architecture (diagram) and the technologies involved",
              "- The internal execution flow", "- Code location and how to run it", "- Tests, performance notes, security notes, deployment notes", ""]
    write("PROJECT_TRACKER.md", "\n".join(lines))

    # ---- INTERVIEW_TRACKER.md
    it = prior_ticks("INTERVIEW_TRACKER.md")
    lines = ["# Interview preparation tracker\n", "Tick an area when you can answer its questions aloud, without notes, and explain the reasoning. Ticks survive rebuilds.\n", "## Areas\n"]
    for a in C.INTERVIEW_AREAS:
        lines.append(f"- [{'x' if f'interview/{slugify(a)}' in it else ' '}] {a} `interview/{slugify(a)}`")
    lines += ["", "## Module reviews\n", "| Module | Review page | Status |", "|---|---|---|"]
    for mid in MODORDER:
        m = MOD[mid]
        rev = m["lessons"][-1]
        if rev["kind"] == "review":
            lines.append(f"| {mlabel(mid)} {m['short']} | `{rev['path']}` (phase {PHASE_NO[rev['phase']]}{', backfill' if rev['backfill'] else ''}) | {'written' if rev['ready'] else 'planned'} |")
        else:
            lines.append(f"| {mlabel(mid)} {m['short']} | questions inside each lesson | n/a |")
    lines += ["", "## The seven roles\n", "See `interview-preparation/index.html` for responsibilities, skills and progression.\n"]
    write("INTERVIEW_TRACKER.md", "\n".join(lines))

    # ---- CONCEPT_DEPENDENCIES.md
    lines = ["# Concept dependencies\n", "Generated from `tools/curriculum.py`. Nothing is taught before what it depends on.\n", "## Module prerequisites\n",
             "| Module | Needs first | Unlocks |", "|---|---|---|"]
    for mid in MODORDER:
        m = MOD[mid]
        lines.append(f"| {mlabel(mid)} {m['short']} | {', '.join(mlabel(n) for n in m['needs']) or '-'} | {', '.join(mlabel(x['id']) for x in unlocks(mid)) or '-'} |")
    lines += ["", "## Cross-module lesson requirements (the build fails if the path order breaks one)\n", "| Lesson | Needs first |", "|---|---|"]
    lines += [f"| `{k}` | {', '.join('`' + r + '`' for r in v)} |" for k, v in C.LESSON_REQUIRES.items()]
    lines += ["", "## Chains of ideas\n"] + [f"- **{n}:** {c}" for n, c in C.CHAINS]
    lines += ["", "## Concepts the brief did not list\n", "| Concept | Why | Taught in |", "|---|---|---|"] + [f"| {a} | {b} | `{c}` |" for a, b, c in C.MISSING_PREREQS]
    lines += ["", "## Direct edges after removing shortcuts\n", "```"] + [f"{mlabel(a)} -> {mlabel(b)}" for a, b in reduced_edges()] + ["```", ""]
    write("CONCEPT_DEPENDENCIES.md", "\n".join(lines))


# ----------------------------------------------------------------------------- link validation
def validate_links():
    skip = ("assets", "src", "tools", "examples", "datasets", "research-papers")
    pages = list(ROOT.glob("*.html")) + [p for d in ROOT.iterdir() if d.is_dir() and d.name not in skip and not d.name.startswith(".") for p in d.glob("*.html")]
    pages = [p for p in pages if ".__probe" not in p.name]        # transient copies made by tools/verify.py
    ids, texts = {}, {}
    for p in pages:
        t = p.read_text(encoding="utf-8")
        texts[p] = t
        ids[p] = set(re.findall(r'\sid="([^"]+)"', t))
    for p, t in texts.items():
        for attr, href in re.findall(r'(?<![\w-])(href|src)="([^"]+)"', t):   # (?<![\w-]) skips data-src (mermaid source)
            if re.match(r"(https?:|mailto:|data:|javascript:)", href) or href == "#":
                continue
            path, _, frag = href.partition("#")
            target = p if not path else (p.parent / path).resolve()
            rel = p.relative_to(ROOT)
            if not path and frag:
                if frag not in ids[p] and not frag.startswith("renderall"):
                    err(str(rel), f"broken in-page anchor #{frag}")
                continue
            if not target.exists():
                err(str(rel), f"broken link {href}")
            elif frag and target in ids and frag not in ids[target]:
                err(str(rel), f"anchor #{frag} not found in {target.relative_to(ROOT)}")


# ----------------------------------------------------------------------------- main
def main():
    for p in C.PHASES:
        assert "milestone" in p, f'phase {p["id"]} needs a milestone'
    # a module's own prerequisites must have STARTED before the module starts (its first lesson in SEQ)
    first_pos = {}
    for l in SEQ:
        first_pos.setdefault(LESSON[l["id"]][0]["id"], POS[l["id"]])
    for m in MODS:
        for n in m["needs"]:
            if n not in first_pos or m["id"] not in first_pos:
                err("curriculum", f'{m["id"]} or its prerequisite {n} has no lesson on the path')
            elif first_pos[n] > first_pos[m["id"]]:
                err("curriculum", f'{m["id"]} needs {n}, but {n} starts later on the path')
    # lesson-level requirements that cross module boundaries: the required lesson must come strictly earlier
    for lid, reqs in C.LESSON_REQUIRES.items():
        if lid not in LESSON:
            err("curriculum", f"LESSON_REQUIRES names unknown lesson {lid}")
            continue
        for r in reqs:
            if r not in LESSON:
                err("curriculum", f"LESSON_REQUIRES: {lid} needs unknown lesson {r}")
            elif r not in POS or lid not in POS:
                err("curriculum", f"LESSON_REQUIRES: {lid} or {r} is not placed by PATH, so its order cannot be checked")
            elif POS[r] >= POS[lid]:
                err("curriculum", f"{lid} (phase {PHASE_NO[LESSON[lid][1]['phase']]}) needs {r} (phase {PHASE_NO[LESSON[r][1]['phase']]}), which comes later on the path")
    for _, _, lid in C.MANDATORY_DIAGRAMS:
        if lid not in LESSON:
            err("curriculum", f"mandatory diagram points at unknown lesson {lid}")
    for _, _, lid in C.MISSING_PREREQS:
        if lid not in LESSON:
            err("curriculum", f"missing-prerequisite entry points at unknown lesson {lid}")
    for n, _, mid, ph, _ in C.PROJECT_STAGES:
        if mid not in MOD or ph not in PHASE:
            err("curriculum", f"project stage {n} points at unknown module or phase")
        else:
            built = [PHASE_NO[l["phase"]] for l in MOD[mid]["lessons"] if l["phase"] == ph]
            if not built:
                err("curriculum", f"project stage {n} is built in phase {PHASE_NO[ph]}, but module {mid} has no lesson in that phase")

    if ERRORS:                      # a broken course shape must not produce half-built pages
        print(f"{len(ERRORS)} ERROR(S) in the curriculum, nothing was built:")
        for e in ERRORS:
            print("  error:", e)
        sys.exit(1)

    build_curriculum_js()
    lesson_info = {}
    for m in MODS:
        total = sum(1 for l in m["lessons"] if l["kind"] == "lesson")
        n = 0
        for l in m["lessons"]:
            if l["kind"] == "lesson":
                n += 1
            if l["ready"]:
                lesson_info[l["id"]] = build_lesson(m, l, n, total)
        build_module_index(m)
    build_generic_pages()
    build_roadmap()
    build_dashboard()
    build_index_pages(lesson_info)
    build_markdown_files()
    validate_links()

    ready = sum(1 for m in MODS for l in m["lessons"] if l["ready"])
    total = sum(len(m["lessons"]) for m in MODS)
    diagrams = sum(len(i["ctx"].diagrams) + len(i["ctx"].svgs) + len(i["ctx"].imgs) for i in lesson_info.values())
    print(f"built {len(lesson_info)} lesson pages ({ready}/{total} written), {len(MODS)} module pages, {diagrams} lesson diagrams")
    bp = [l for l in SEQ if not l["backfill"]]
    print(f"path: {len(bp)} lessons, {sum(l['hours'] for l in bp) + stage_hours():g} h with stage time; backfill: {len(SEQ) - len(bp)} lessons, {sum(l['hours'] for l in SEQ if l['backfill']):g} h")
    for w in WARNINGS:
        print("  warning:", w)
    if ERRORS:
        print(f"\n{len(ERRORS)} ERROR(S):")
        for e in ERRORS:
            print("  error:", e)
        sys.exit(1)
    print("validation passed")


if __name__ == "__main__":
    main()
