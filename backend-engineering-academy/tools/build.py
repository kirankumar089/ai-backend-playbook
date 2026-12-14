#!/usr/bin/env python3
"""
Build the Backend Engineering Academy.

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
    ("what", "What is it?"), ("why", "Why does it exist?"), ("internals", "What happens internally?"),
    ("how", "How does it work?"), ("visual", "Visual explanation"), ("analogy", "Real-world analogy"),
    ("example", "Practical example"), ("enterprise", "Real enterprise example"), ("mistakes", "Common mistakes"),
    ("when", "When should we use it?"), ("alternatives", "Alternatives & trade-offs"),
    ("interview", "Interview perspective"), ("exercise", "Hands-on exercise"), ("senior", "Senior engineer perspective"),
]
STEP_IDS = [s for s, _ in STEPS]
STEP_LABEL = dict(STEPS)
SEC_COLORS = ["what", "why", "internals", "how", "visual", "analogy", "example", "enterprise", "mistakes", "when"]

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
        lessons.append(dict(slug="interview", title="Module review & interview preparation",
                            covers="Fundamental, intermediate and advanced questions; debugging and design scenarios; senior follow-ups",
                            hours=3.0, kind="review"))
        for l in lessons:
            l["id"] = f'{m["id"]}/{l["slug"]}'
            l["path"] = f'{m["slug"]}/{l["slug"]}.html'
            l["ready"] = (SRC / m["slug"] / f'{l["slug"]}.html').exists()
            l.setdefault("kind", "lesson")
        m["lessons"] = lessons
        m["path"] = f'{m["slug"]}/index.html'
        mods.append(m)
    return mods


MODS = load_curriculum()
MOD = {m["id"]: m for m in MODS}
LESSON = {l["id"]: (m, l) for m in MODS for l in m["lessons"]}
PHASE_OF = {mid: p for p in C.PHASES for mid in p["modules"]}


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
        self.qas = {"fundamental": 0, "intermediate": 0, "advanced": 0}
        self.codeblocks = 0
        self.widgets = 0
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


def render_output(m, ctx):
    a = attrs_of(m.group(1))
    text = textwrap.dedent(m.group(2).strip("\n")).rstrip()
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
    return (f'<div class="widget"><div class="widget-head">{code_md(a.get("title", "Interactive"))}<span class="pill accent">Interactive</span></div>'
            f'<div class="widget-body" data-widget="{esc(a["name"])}"></div></div>')


def render_callout(m, ctx):
    a = attrs_of(m.group(1))
    kind = a.get("type", "note")
    labels = {"tip": "Tip", "note": "Note", "warn": "Watch out", "danger": "Danger", "misconception": "Common misconception",
              "senior": "Senior engineer's note", "key": "Key idea"}
    title = a.get("title") or labels.get(kind, "Note")
    return f'<div class="callout {kind}"><p class="callout-title">{code_md(title)}</p>{m.group(2)}</div>'


def render_campushub(m, ctx):
    a = attrs_of(m.group(1))
    return (f'<div class="sms-box"><header><span class="sms-badge">CAMPUSHUB</span>{code_md(a.get("title", "How this applies to our project"))}</header>'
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
    text = re.sub(r"<output\b([^>]*)>(.*?)</output>", lambda m: render_output(m, ctx), text, flags=re.S)
    text = re.sub(r"<diagram\b([^>]*)>(.*?)</diagram>", lambda m: render_diagram(m, ctx), text, flags=re.S)
    text = re.sub(r"<widget\b([^>]*?)/>", lambda m: render_widget(m, ctx), text, flags=re.S)
    for _ in range(3):                                   # callouts may nest one level of other custom tags
        text = re.sub(r"<callout\b([^>]*)>(.*?)</callout>", lambda m: render_callout(m, ctx), text, flags=re.S)
    text = re.sub(r"<qa\b([^>]*)>(.*?)</qa>", lambda m: render_qa(m, ctx), text, flags=re.S)
    text = re.sub(r"<hint\b([^>]*)>(.*?)</hint>", lambda m: render_details("hint", "Hint")(m, ctx), text, flags=re.S)
    text = re.sub(r"<deep\b([^>]*)>(.*?)</deep>", lambda m: render_details("deep", "Go deeper")(m, ctx), text, flags=re.S)
    text = re.sub(r"<campushub\b([^>]*)>(.*?)</campushub>", lambda m: render_campushub(m, ctx), text, flags=re.S)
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
        err(ctx.where, f"steps must be all 14, in order. missing={missing} order_ok={[s for s in seen if s in STEP_IDS] == sorted((s for s in seen if s in STEP_IDS), key=STEP_IDS.index)}")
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
    for tag in ("step", "sec", "diagram", "codeblock", "output", "qa", "hint", "deep", "callout", "campushub", "widget", "lede", "objectives", "prereq", "page"):
        if re.search(rf"</?{tag}\b", html_text):
            err(ctx.where, f"unprocessed <{tag}> tag left in output (unclosed or misplaced?)")


# ----------------------------------------------------------------------------- page shell
NAV = [("index.html", "Dashboard", "dash"), ("roadmap.html", "Roadmap", "road"), ("projects/campushub.html", "CampusHub", "proj"),
       ("interview-preparation/index.html", "Interview prep", "int"), ("exercises/index.html", "Exercises", "ex"), ("diagrams/index.html", "Diagrams", "dia")]

THEME_BOOT = ("<script>(function(){var r=document.documentElement;try{var t=localStorage.getItem('academy.theme')||"
              "(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');r.setAttribute('data-theme',t);"
              "if(localStorage.getItem('academy.code')==='dark')r.setAttribute('data-code','dark');}"
              "catch(e){r.setAttribute('data-theme','light');}})();</script>")

SVG_SEARCH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>'
SVG_MENU = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h16"/></svg>'
SVG_THEME = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>'


def shell(*, title, page_dir, body, active="", sidebar="", toc=False, scripts_body=None, langs=(), mermaid=False, widgets=False, description=""):
    up = "../" * (page_dir.count("/") + 1) if page_dir else ""
    base = up if up else "./"
    root_attr = (up.rstrip("/") or ".")
    nav = "".join(f'<a href="{base}{href}" class="{"active" if key == active else ""}">{label}</a>' for href, label, key in NAV)
    langs_js = "".join(f'<script src="{base}assets/vendor/lang-{l}.min.js"></script>' for l in sorted(set(langs) & EXTRA_LANG_PACKS))
    scripts = [f'<script src="{base}assets/js/curriculum.js"></script>',
               f'<script src="{base}assets/vendor/highlight.min.js"></script>', langs_js]
    if mermaid:
        scripts.append(f'<script src="{base}assets/vendor/mermaid.min.js"></script>')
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
<title>{esc(title)} · Backend Engineering Academy</title>
<meta name="description" content="{esc(description or title)}">
{THEME_BOOT}
<link rel="stylesheet" href="{base}assets/css/academy.css">
</head>
<body>
<header class="topbar">
  <button class="icon-btn" id="sidebar-toggle" aria-label="Toggle lesson list">{SVG_MENU}</button>
  <a class="brand" href="{base}index.html"><span class="brand-mark">BE</span><span>Backend Engineering Academy</span></a>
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
        items.append(f'<li class="{cls}" data-lesson="{l["id"]}"><{tag}{open_attr} style="display:flex;gap:10px;align-items:flex-start;padding:8px 10px"><span class="nav-num">{label}</span>'
                     f'<span>{esc(l["title"])}<span class="nav-meta">{hours_fmt(l["hours"])}{"" if l["ready"] else " · planned"}</span></span></{tag}></li>')
    allm = []
    for m in MODS:
        ready = sum(1 for l in m["lessons"] if l["ready"])
        allm.append(f'<li class="nav-item{" current" if m["id"] == mod["id"] else ""}"><a href="../{m["path"]}"><span class="nav-num">{m["num"]}</span>'
                    f'<span>{esc(m["short"])}<span class="nav-meta">{ready}/{len(m["lessons"])} ready</span></span></a></li>')
    return (f'<div class="nav-group-title"><a href="index.html">Module {mod["num"]} · {esc(mod["short"])}</a></div><ul class="nav-list">{"".join(items)}</ul>'
            f'<details class="nav-modules"><summary>All modules</summary><ul class="nav-list">{"".join(allm)}</ul></details>')


def sequence_neighbors(lid):
    """Previous/next page across the whole course in recommended study order."""
    seq = []
    for mid in C.STUDY_ORDER:
        for l in MOD[mid]["lessons"]:
            seq.append(l)
    ids = [l["id"] for l in seq]
    i = ids.index(lid)
    prev = seq[i - 1] if i > 0 else None
    nxt = seq[i + 1] if i + 1 < len(seq) else None
    return prev, nxt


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
        if len(ctx.diagrams) < 3:
            warn(where, f"only {len(ctx.diagrams)} diagrams (aim for 3+)")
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
             f'<span class="pill">Module {mod["num"]} · {esc(mod["short"])}</span>']
    if not is_review:
        pills.append('<span class="pill green">14-step lesson</span>')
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
                     langs=ctx.langs, mermaid=ctx.has_mermaid, widgets=ctx.widgets > 0, description=lede and strip_tags(lede))
    write(lesson["path"], html_out)
    exercise = re.search(r'<section class="step" data-step="exercise".*?<h2[^>]*>(.*?)</h2>(.*?)</section>', body, flags=re.S)
    ex_summary = ""
    if exercise:
        first_p = re.search(r"<p>(.*?)</p>", exercise.group(2), flags=re.S)
        ex_summary = strip_tags(first_p.group(1)) if first_p else ""
    return dict(ctx=ctx, exercise_title=strip_tags(exercise.group(1)) if exercise else "", exercise_summary=ex_summary)


# ----------------------------------------------------------------------------- generated pages
def unlocks(mid):
    return [m for m in MODS if mid in m["needs"]]


def build_module_index(mod):
    page_dir = mod["slug"]
    phase = PHASE_OF[mod["id"]]
    order_pos = C.STUDY_ORDER.index(mod["id"]) + 1
    lessons = [l for l in mod["lessons"] if l["kind"] == "lesson"]
    ready = sum(1 for l in mod["lessons"] if l["ready"])
    total_h = sum(l["hours"] for l in mod["lessons"])
    rows, n = [], 0
    for l in mod["lessons"]:
        is_review = l["kind"] == "review"
        if not is_review:
            n += 1
        href = l["path"].split("/", 1)[1]
        title = f'<a href="{href}">{esc(l["title"])}</a>' if l["ready"] else esc(l["title"])
        chip = '<span class="chip ready">Ready</span>' if l["ready"] else '<span class="chip planned">Planned</span>'
        rows.append(f'<tr data-lesson="{l["id"]}"><td class="num">{"★" if is_review else n}</td><td><strong>{title}</strong>'
                    f'<br><span style="color:var(--text-3);font-size:.86rem">{esc(l["covers"])}</span></td>'
                    f'<td class="num">{hours_fmt(l["hours"])}</td><td>{chip}</td></tr>')
    needs = "".join(f'<li><a href="../{MOD[x]["path"]}">Module {MOD[x]["num"]} · {esc(MOD[x]["short"])}</a></li>' for x in mod["needs"]) or "<li>Nothing: this is a starting point.</li>"
    opens = "".join(f'<li><a href="../{m["path"]}">Module {m["num"]} · {esc(m["short"])}</a></li>' for m in unlocks(mod["id"])) or "<li>Nothing further: this is the top of the stack.</li>"
    outcomes = "".join(f"<li>{esc(o)}</li>" for o in mod["outcomes"])
    stage_title, stage_text = mod["stage"]
    proj_h = C.PROJECT_HOURS_PER_MODULE
    body = f"""<article>
<header class="lesson-header"><p class="eyebrow"><span class="crumb"><a href="../index.html">Academy</a> / Phase: {esc(phase["name"])}</span><span>Module {mod["num"]} · position {order_pos} of {len(C.STUDY_ORDER)} in the recommended order</span></p>
<h1>{esc(mod["title"])}</h1><p class="lede">{esc(mod["summary"])}</p>
<div class="meta-row"><span class="pill accent">{hours_fmt(total_h)} lessons + {hours_fmt(proj_h)} project work</span><span class="pill">{len(lessons)} lessons + review</span>
<span class="pill {"green" if ready == len(mod["lessons"]) else "amber"}">{ready} of {len(mod["lessons"])} ready</span></div>
<div class="objectives"><h2>What you will be able to do</h2><ul>{outcomes}</ul></div></header>
<section class="step" data-step="what" id="sec-project"><div class="step-head"><span class="step-chip">★</span><span class="step-label">CampusHub project</span></div>
<h2 data-toc="CampusHub stage">{esc(stage_title)}</h2><p>{esc(stage_text)}</p>
<p>See the whole journey on the <a href="../projects/campushub.html">CampusHub project page</a>.</p></section>
<section class="step" data-step="how" id="sec-lessons"><div class="step-head"><span class="step-chip">1</span><span class="step-label">Lessons</span></div>
<h2 data-toc="Lessons">Lessons in this module</h2>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Lesson</th><th>Time</th><th>Status</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<p>Every lesson follows the same 14 steps, from <em>What is it?</em> to <em>Senior engineer perspective</em>. The last item is the module review: graded questions, debugging scenarios and design decisions.</p></section>
<section class="step" data-step="why" id="sec-deps"><div class="step-head"><span class="step-chip">2</span><span class="step-label">Dependencies</span></div>
<h2 data-toc="Dependencies">Where this module fits</h2>
<div class="cols-2"><div class="card"><h4>Do these first</h4><ul>{needs}</ul></div><div class="card"><h4>This module unlocks</h4><ul>{opens}</ul></div></div></section>
</article>{pager_for_module(mod, page_dir)}"""
    write(mod["path"], shell(title=mod["title"], page_dir=page_dir, body=body, sidebar=sidebar_for(mod, ""), toc=True, description=mod["summary"]))


def pager_for_module(mod, page_dir):
    first = mod["lessons"][0]
    if first["ready"]:
        return f'<nav class="pager"><span></span><a class="next" href="{first["slug"]}.html"><span class="dir">Start the module</span><span class="ttl">{esc(first["title"])}</span></a></nav>'
    return ""


def phase_weeks(phase, hpw):
    h = sum(l["hours"] for mid in phase["modules"] for l in MOD[mid]["lessons"]) + C.PROJECT_HOURS_PER_MODULE * len(phase["modules"])
    return h, math.ceil(h / hpw)


def dependency_mermaid():
    lines = ["flowchart LR"]
    for p in C.PHASES:
        lines.append(f'  subgraph {p["id"]}["{p["name"]}"]')
        for mid in p["modules"]:
            m = MOD[mid]
            lines.append(f'    {mid}["{m["num"]} · {m["short"]}"]')
        lines.append("  end")
    for m in MODS:
        for n in m["needs"]:
            lines.append(f"  {n} --> {m['id']}")
    return "\n".join(lines)


def order_mermaid():
    lines = ["flowchart LR"]
    prev = None
    for i, mid in enumerate(C.STUDY_ORDER, 1):
        m = MOD[mid]
        lines.append(f'  s{i}["{i}. M{m["num"]} {m["short"]}"]')
        if prev:
            lines.append(f"  {prev} --> s{i}")
        prev = f"s{i}"
    return "\n".join(lines)


ORDER_REASON = {
    "m15": "Placed right after both frameworks, while you still remember the code you want to test.",
    "m09": "Before messaging: caching is the gentler first scaling step, and CampusHub hits slow reads before it needs events.",
    "m08": "After caching: events are a bigger conceptual jump and need databases and a framework in your head.",
    "m11": "Before Docker: a container is a Linux process with extra isolation, so Linux has to come first.",
}


def folder_tree():
    lines = ["backend-engineering-academy/", "  index.html                dashboard: progress, modules, search", "  roadmap.html / roadmap.md   this plan", "  README.md  PROGRESS.md",
             "  assets/                   css, js, vendored mermaid + highlight.js (works offline)"]
    for m in MODS:
        ready = sum(1 for l in m["lessons"] if l["ready"])
        lines.append(f'  {m["slug"] + "/":<22}  module {m["num"]:<2} {m["short"]}  ({ready}/{len(m["lessons"])} ready)')
    lines += ["  projects/                 the CampusHub project, stage by stage", "  diagrams/                 gallery of every diagram in the academy",
              "  exercises/                every hands-on exercise in one place", "  interview-preparation/    questions by module and level",
              "  examples/                 runnable code that the lessons quote (Java 21, Python 3)", "  src/                      lesson sources (tag-based HTML)", "  tools/                    curriculum.py, build.py, verify.py, AUTHORING.md"]
    return "\n".join(lines)


def build_roadmap():
    hpw = 10
    total_lessons_h = sum(l["hours"] for m in MODS for l in m["lessons"])
    total_proj_h = C.PROJECT_HOURS_PER_MODULE * len(MODS)
    grand = total_lessons_h + total_proj_h
    phase_rows, week = [], 0
    for i, p in enumerate(C.PHASES, 1):
        h, w = phase_weeks(p, hpw)
        mods = ", ".join(f'M{MOD[x]["num"]}' for x in p["modules"])
        phase_rows.append(f'<tr><td><strong>{i}. {esc(p["name"])}</strong></td><td>{mods}</td><td class="num">{h:g} h</td><td class="num">weeks {week + 1}–{week + w}</td><td>{esc(p["milestone"])}</td></tr>')
        week += w
    order_rows = "".join(
        f'<tr><td class="num">{i}</td><td><strong>M{MOD[mid]["num"]}</strong> {esc(MOD[mid]["title"])}</td>'
        f'<td>{", ".join("M" + str(MOD[n]["num"]) for n in MOD[mid]["needs"]) or "-"}</td><td>{esc(ORDER_REASON.get(mid, ""))}</td></tr>'
        for i, mid in enumerate(C.STUDY_ORDER, 1))
    stage_rows = "".join(f'<tr><td><strong>M{MOD[mid]["num"]}</strong></td><td>{esc(MOD[mid]["stage"][0])}</td><td>{esc(MOD[mid]["stage"][1])}</td></tr>' for mid in C.STUDY_ORDER)
    progress = "".join(
        f'<tr><td>M{m["num"]}</td><td>{esc(m["short"])}</td><td class="num">{sum(1 for l in m["lessons"] if l["ready"])}/{len(m["lessons"])}</td><td class="num">{sum(l["hours"] for l in m["lessons"]):g} h</td></tr>' for m in MODS)
    chains = ("<ul><li><strong>Request handling:</strong> operating systems → processes and threads → concurrency → asynchronous programming → backend request handling → thread pools → performance.</li>"
              "<li><strong>Web path:</strong> networking → HTTP → REST APIs → reverse proxy → load balancer → API gateway → microservices.</li>"
              "<li><strong>Data path:</strong> SQL → transactions → indexes → connection pooling → database scaling → distributed systems.</li></ul>")
    weeks_total = week
    body = f"""<section class="hero" style="padding-top:56px"><div class="hero-in"><p class="eyebrow">Roadmap</p><h1>The complete <em>learning roadmap</em></h1>
<p class="lede">{len(MODS)} modules, {sum(len(m["lessons"]) for m in MODS)} lessons and module reviews, one evolving project. About {grand:g} hours of study and practice: roughly {weeks_total} weeks at {hpw} hours a week.</p></div></section>
<div class="wide">

<h2 class="section-title page-h2" id="map">1 · The map: seven phases</h2>
<p class="section-sub">Each phase ends with a milestone you can demonstrate. Do not move on until you can.</p>
<div class="table-wrap"><table><thead><tr><th>Phase</th><th>Modules</th><th>Effort</th><th>At {hpw} h/week</th><th>Milestone</th></tr></thead><tbody>{"".join(phase_rows)}</tbody></table></div>

<h2 class="section-title page-h2" id="order">2 · Recommended learning order</h2>
<p class="section-sub">The module numbers follow your brief and never change. The <em>study</em> order differs from the numbers in four places, each for a reason.</p>
<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span><div class="mermaid" data-src="{esc(order_mermaid())}" role="img" aria-label="Study order"></div></div>
<figcaption><strong>Study order.</strong> Follow the arrows left to right.</figcaption></figure>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Module</th><th>Needs</th><th>Why here</th></tr></thead><tbody>{order_rows}</tbody></table></div>

<h2 class="section-title page-h2" id="deps">3 · Dependencies between modules</h2>
<p class="section-sub">An arrow means "you need this first". Concepts are taught as chains, not as isolated topics:</p>{chains}
<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span><div class="mermaid" data-src="{esc(dependency_mermaid())}" role="img" aria-label="Module dependencies"></div></div>
<figcaption><strong>Module dependency graph.</strong> Grouped by phase. Modules with no incoming arrows (1) can be started immediately.</figcaption></figure>

<h2 class="section-title page-h2" id="structure">4 · Folder and documentation structure</h2>
<p class="section-sub">One folder per module, one HTML file per lesson. Open <code>index.html</code> in a browser: no server is needed.</p>
<div class="tree">{esc(folder_tree())}</div>

<h2 class="section-title page-h2" id="timeline">5 · Timeline and milestones</h2>
<div class="cols-3">
<div class="card"><h4>Steady · 10 h/week</h4><p><strong>{math.ceil(grand / 10)} weeks</strong> (~{math.ceil(grand / 10 / 4.3)} months). Recommended alongside a full-time job.</p></div>
<div class="card"><h4>Focused · 20 h/week</h4><p><strong>{math.ceil(grand / 20)} weeks</strong> (~{math.ceil(grand / 20 / 4.3)} months).</p></div>
<div class="card"><h4>Light · 5 h/week</h4><p><strong>{math.ceil(grand / 5)} weeks</strong> (~{math.ceil(grand / 5 / 4.3)} months). Fine, if you do the exercises.</p></div></div>
<p>Hours include reading, running the examples and doing each exercise, plus {C.PROJECT_HOURS_PER_MODULE:g} hours per module applying the material to CampusHub. They exclude the time to <em>master</em> a topic, which comes from using it at work.</p>

<h2 class="section-title page-h2" id="project">6 · CampusHub: how the project evolves</h2>
<p class="section-sub">{esc(C.PROJECT["tagline"])} Each module adds one capability, in study order.</p>
<div class="table-wrap"><table><thead><tr><th>Module</th><th>Stage</th><th>What changes in CampusHub</th></tr></thead><tbody>{stage_rows}</tbody></table></div>

<h2 class="section-title page-h2" id="status">7 · Content status</h2>
<div class="table-wrap"><table><thead><tr><th>Module</th><th>Name</th><th>Lessons ready</th><th>Study time</th></tr></thead><tbody>{progress}</tbody></table></div>
</div>"""
    write("roadmap.html", shell(title="Learning roadmap", page_dir="", body=f'<div>{body}</div>', active="road", mermaid=True, description="The complete backend engineering learning roadmap"))
    # markdown twin
    md = [f"# Backend Engineering Academy: learning roadmap\n",
          f"{len(MODS)} modules · about {grand:g} hours · roughly {weeks_total} weeks at {hpw} h/week. Open `roadmap.html` for diagrams.\n", "## Phases and milestones\n",
          "| Phase | Modules | Effort | At 10 h/week | Milestone |", "|---|---|---|---|---|"]
    week = 0
    for i, p in enumerate(C.PHASES, 1):
        h, w = phase_weeks(p, hpw)
        md.append(f'| {i}. {p["name"]} | {", ".join("M" + str(MOD[x]["num"]) for x in p["modules"])} | {h:g} h | weeks {week + 1}-{week + w} | {p["milestone"]} |')
        week += w
    md += ["", "## Recommended order\n", "| # | Module | Needs | Note |", "|---|---|---|---|"]
    for i, mid in enumerate(C.STUDY_ORDER, 1):
        md.append(f'| {i} | M{MOD[mid]["num"]} {MOD[mid]["title"]} | {", ".join("M" + str(MOD[n]["num"]) for n in MOD[mid]["needs"]) or "-"} | {ORDER_REASON.get(mid, "")} |')
    md += ["", "## Dependency chains\n",
           "- Operating systems → processes and threads → concurrency → asynchronous programming → request handling → thread pools → performance",
           "- Networking → HTTP → REST → reverse proxy → load balancer → API gateway → microservices",
           "- SQL → transactions → indexes → connection pooling → database scaling → distributed systems", "", "## Folder structure\n", "```", folder_tree(), "```", "",
           "## CampusHub stages\n", "| Module | Stage | What changes |", "|---|---|---|"]
    for mid in C.STUDY_ORDER:
        md.append(f'| M{MOD[mid]["num"]} | {MOD[mid]["stage"][0]} | {MOD[mid]["stage"][1]} |')
    write("roadmap.md", "\n".join(md) + "\n")


def build_dashboard():
    total = sum(len(m["lessons"]) for m in MODS)
    ready = sum(1 for m in MODS for l in m["lessons"] if l["ready"])
    hours = sum(l["hours"] for m in MODS for l in m["lessons"]) + C.PROJECT_HOURS_PER_MODULE * len(MODS)
    phases_html = []
    for i, p in enumerate(C.PHASES, 1):
        cards = []
        for mid in p["modules"]:
            m = MOD[mid]
            r = sum(1 for l in m["lessons"] if l["ready"])
            state = "ready" if r else "planned"
            chip = f'<span class="chip ready">{r}/{len(m["lessons"])} ready</span>' if r else '<span class="chip planned">Planned</span>'
            cards.append(f'<a class="module-card {"" if r else "planned"}" style="--c:var(--c-{m["color"]})" href="{m["path"]}" data-module-card="{m["id"]}">'
                         f'<div class="mc-top"><span class="mc-num">{m["num"]}</span><h4>{esc(m["title"])}</h4></div><p>{esc(m["summary"])}</p>'
                         f'<div class="bar"><span></span></div><div class="mc-foot">{chip}<span class="chip">{hours_fmt(sum(l["hours"] for l in m["lessons"]))}</span>'
                         f'<span class="chip mc-progress">0 / {len(m["lessons"])} lessons done</span></div></a>')
        phases_html.append(f'<div class="phase"><div class="phase-head"><h3>Phase {i} · {esc(p["name"])}</h3><span>{esc(p["blurb"])}</span></div><div class="module-grid">{"".join(cards)}</div></div>')
    method = "".join(f'<div style="--c:var(--c-{c})"><b>{i}</b>{label}</div>' for i, ((_, label), c) in enumerate(
        zip(STEPS, ["blue", "amber", "violet", "teal", "pink", "green", "blue", "slate", "red", "teal", "amber", "violet", "green", "pink"]), 1))
    first = next((l for mid in C.STUDY_ORDER for l in MOD[mid]["lessons"] if l["ready"]), None)
    start_href = first["path"] if first else "roadmap.html"
    body = f"""<div data-dashboard>
<section class="hero"><div class="hero-in"><p class="eyebrow">Backend Engineering Academy</p>
<h1>Learn how real backend systems are <em>designed, shipped and kept alive</em>.</h1>
<p class="lede">From how a CPU runs your code to Kubernetes, distributed systems and incident response, taught through one evolving project, {esc(C.PROJECT["name"])}. Every topic explains <strong>why</strong> before <strong>how</strong>, with diagrams, runnable code, and a senior engineer's view of the trade-offs.</p>
<div class="hero-actions"><a class="btn primary lg" href="{start_href}">Start with Module 1</a><a class="btn lg" href="roadmap.html">See the roadmap</a><a class="btn lg" href="projects/campushub.html">Meet CampusHub</a></div>
<div class="continue" id="continue-box"><div class="grow"><small class="cont-mod"></small><strong class="cont-title"></strong></div><a class="btn primary" href="#">Continue</a></div></div></section>
<div class="wide">
<div class="stats"><div class="stat"><div class="v" id="stat-done">0 / {total}</div><div class="k">lessons completed</div><div class="bar" style="margin-top:10px"><span id="overall-bar"></span></div></div>
<div class="stat"><div class="v" id="stat-ready">{ready} / {total}</div><div class="k">lessons written so far</div></div>
<div class="stat"><div class="v" id="stat-hours">0 h</div><div class="k">study time completed (of ~{hours:g} h)</div></div>
<div class="stat"><div class="v">{len(MODS)}</div><div class="k">modules in 7 phases</div></div></div>
<h2 class="section-title">How every lesson is taught</h2>
<p class="section-sub">Fourteen steps, in the same order, every time: so you always know where to look, and nothing important is skipped.</p>
<div class="method">{method}</div>
<h2 class="section-title">The curriculum</h2>
<p class="section-sub">Phases are in recommended study order. Module numbers match your original brief; the cards show what is ready now. Press <kbd>/</kbd> anywhere to search.</p>
{"".join(phases_html)}
<p class="footer" style="margin-top:3rem">Progress is stored in this browser (localStorage). Nothing leaves your machine.</p></div></div>"""
    write("index.html", shell(title="Dashboard", page_dir="", body=body, active="dash", description="Backend Engineering Academy learning dashboard"))


def build_curriculum_js():
    import json
    mods = []
    for m in MODS:
        mods.append(dict(id=m["id"], num=m["num"], slug=m["slug"], title=m["title"], short=m["short"], color=m["color"],
                         lessons=[dict(id=l["id"], title=l["title"], href=l["path"], covers=l["covers"], hours=l["hours"], ready=l["ready"]) for l in m["lessons"]]))
    data = dict(modules=mods, studyOrder=C.STUDY_ORDER, phases=[dict(id=p["id"], name=p["name"], modules=p["modules"]) for p in C.PHASES])
    write("assets/js/curriculum.js", "/* generated by tools/build.py: do not edit */\nwindow.ACADEMY = " + json.dumps(data, indent=1) + ";\n")


def build_generic_pages():
    pages = []
    for f in sorted((SRC / "projects").glob("*.html")) if (SRC / "projects").exists() else []:
        where = f"src/projects/{f.name}"
        ctx = Ctx(where, "projects")
        text = f.read_text(encoding="utf-8")
        head = re.search(r"<page\b([^>]*?)/>", text, flags=re.S)
        if not head:
            err(where, 'missing <page title=".." lede=".."/>')
            continue
        a = attrs_of(head.group(1))
        text = text.replace(head.group(0), "")
        text = expand_inline_tags(text, ctx)
        text = expand_secs(text, ctx)
        text = resolve_lesson_links(text, ctx)
        check_leftovers(text, ctx)
        body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow"><span class="crumb"><a href="../index.html">Academy</a> / Project</span></p>'
                f'<h1>{code_md(a.get("title", ""))}</h1><p class="lede">{code_md(a.get("lede", ""))}</p></header>{text}</div>')
        out = f"projects/{f.name}"
        write(out, shell(title=a.get("title", ""), page_dir="projects", body=body, active="proj", langs=ctx.langs, mermaid=ctx.has_mermaid, widgets=ctx.widgets > 0, description=a.get("lede", "")))
        pages.append(out)
    return pages


def build_index_pages(lesson_info):
    # exercises
    rows = []
    for mid in C.STUDY_ORDER:
        m = MOD[mid]
        for l in m["lessons"]:
            info = lesson_info.get(l["id"])
            if info and info["exercise_title"]:
                rows.append(f'<tr><td>M{m["num"]}</td><td><a href="../{l["path"]}#step-exercise"><strong>{esc(info["exercise_title"])}</strong></a>'
                            f'<br><span style="color:var(--text-3);font-size:.88rem">{esc(l["title"])}</span></td><td>{esc(info["exercise_summary"][:260])}</td></tr>')
    ex_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Exercises</p><h1>Every hands-on exercise</h1>'
               f'<p class="lede">Reading builds recognition; only doing builds skill. One exercise per lesson, collected here in study order. {len(rows)} available so far.</p></header>'
               f'<div class="table-wrap"><table><thead><tr><th>Module</th><th>Exercise</th><th>The task</th></tr></thead><tbody>{"".join(rows) or "<tr><td colspan=3>No lessons written yet.</td></tr>"}</tbody></table></div></div>')
    write("exercises/index.html", shell(title="Exercises", page_dir="exercises", body=ex_body, active="ex"))

    # diagrams
    figs, count = [], 0
    for mid in C.STUDY_ORDER:
        m = MOD[mid]
        for l in m["lessons"]:
            info = lesson_info.get(l["id"])
            if not info:
                continue
            for title, cap, src in info["ctx"].diagrams:
                count += 1
                figs.append(f'<figure class="diagram"><div class="diagram-body"><span class="diagram-hint">Click to enlarge</span><div class="mermaid" data-src="{esc(src)}" role="img" aria-label="{esc(title)}"></div></div>'
                            f'<figcaption><strong>{code_md(title)}.</strong> {code_md(cap)} <a href="../{l["path"]}">From: {esc(l["title"])}</a></figcaption></figure>')
    dia_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Diagram gallery</p><h1>Every diagram in the academy</h1>'
                f'<p class="lede">{count} diagrams so far. Each one shows a real mechanism or flow, not decoration. Click a diagram to zoom.</p></header>{"".join(figs)}</div>')
    write("diagrams/index.html", shell(title="Diagram gallery", page_dir="diagrams", body=dia_body, active="dia", mermaid=True))

    # interview prep
    cards = []
    for mid in C.STUDY_ORDER:
        m = MOD[mid]
        rev = m["lessons"][-1]
        info = lesson_info.get(rev["id"])
        n_lesson_q = sum(sum(lesson_info[l["id"]]["ctx"].qas.values()) for l in m["lessons"] if l["id"] in lesson_info and l["kind"] == "lesson")
        n_rev_q = sum(info["ctx"].qas.values()) if info else 0
        link = f'<a href="../{rev["path"]}">Module review &amp; interview questions</a>' if rev["ready"] else "Module review: planned"
        chip = '<span class="chip ready">Ready</span>' if rev["ready"] else '<span class="chip planned">Planned</span>'
        cards.append(f'<div class="module-card" style="--c:var(--c-{m["color"]})"><div class="mc-top"><span class="mc-num">{m["num"]}</span><h4>{esc(m["title"])}</h4></div>'
                     f'<p>{link}</p><div class="mc-foot">{chip}<span class="chip">{n_rev_q} review questions</span><span class="chip">{n_lesson_q} in lessons</span></div></div>')
    int_body = (f'<div class="page-article"><header class="lesson-header"><p class="eyebrow">Interview preparation</p><h1>Interview &amp; senior-engineer preparation</h1>'
                f'<p class="lede">Each module ends with fundamental, intermediate and advanced questions, real-world debugging scenarios, design-decision scenarios and the follow-ups senior interviewers ask. '
                f'Answers explain the reasoning so you can handle a variation you have never seen.</p></header><div class="module-grid">{"".join(cards)}</div></div>')
    write("interview-preparation/index.html", shell(title="Interview preparation", page_dir="interview-preparation", body=int_body, active="int"))


def build_markdown_files():
    total = sum(len(m["lessons"]) for m in MODS)
    ready = sum(1 for m in MODS for l in m["lessons"] if l["ready"])
    readme = f"""# Backend Engineering Academy

A self-paced course that teaches how complete enterprise backend systems are designed, built, deployed, secured, monitored, scaled and debugged.
Everything is taught through one evolving project, **{C.PROJECT["name"]}**: {C.PROJECT["tagline"]}

## Start here

```bash
open index.html            # macOS; or just double-click it. No server, no internet needed.
```

- `index.html`: dashboard with your progress, every module, and search (press `/`).
- `roadmap.html` (or `roadmap.md`): the plan, study order, dependencies and timeline.
- `projects/campushub.html`: the project and how its architecture evolves.

## How a lesson is taught

Every lesson follows the same 14 steps: {" → ".join(label for _, label in STEPS)}.
Each module ends with a review page of interview questions, debugging scenarios and design decisions.

## Status

{ready} of {total} lessons written. See `PROGRESS.md`.

## Running the code examples

Java examples need JDK 21+, Python examples need Python 3.10+. Each lesson says which file to run.

```bash
cd examples/m01
javac -d /tmp/m01 *.java && java -cp /tmp/m01 RaceConditionDemo
python3 gil_demo.py
```

Timings quoted in lessons were measured on a 10-core Apple-silicon Mac. Yours will differ; the *ratios* and the *reasons* are what matter.

## Maintaining the academy

```bash
python3 tools/build.py      # regenerate pages from tools/curriculum.py and src/, run validation
python3 tools/verify.py     # open every page in headless Chrome: diagrams render, no script errors
```

Lesson authoring format: `tools/AUTHORING.md`.

## Layout

```
{folder_tree()}
```
"""
    write("README.md", readme)

    # PROGRESS.md: regenerate but preserve the learner's ticks
    prev = (ROOT / "PROGRESS.md").read_text(encoding="utf-8") if (ROOT / "PROGRESS.md").exists() else ""
    ticked = set(re.findall(r"- \[[xX]\] .*?`([\w-]+/[\w-]+)`", prev))
    out = ["# Learning progress tracker\n",
           "Two kinds of progress live here. **Content status** (written / planned) is regenerated by `tools/build.py`. "
           "**Your ticks** (`[x]`) are preserved across rebuilds, so edit them freely. The browser dashboard keeps its own copy in localStorage.\n",
           f"Content written: **{ready} / {total}** lessons.\n"]
    for pi, p in enumerate(C.PHASES, 1):
        out.append(f"## Phase {pi}: {p['name']}\n\n> Milestone: {p['milestone']}\n")
        for mid in p["modules"]:
            m = MOD[mid]
            out.append(f"### Module {m['num']}: {m['title']}\n")
            for l in m["lessons"]:
                box = "x" if l["id"] in ticked else " "
                status = "written" if l["ready"] else "planned"
                out.append(f"- [{box}] {l['title']} · {hours_fmt(l['hours'])} · {status} `{l['id']}`")
            out.append(f"- [{'x' if 'project/' + m['id'] in ticked else ' '}] CampusHub: {m['stage'][0]} · {C.PROJECT_HOURS_PER_MODULE:g} h `project/{m['id']}`\n")
    write("PROGRESS.md", "\n".join(out) + "\n")


# ----------------------------------------------------------------------------- link validation
def validate_links():
    pages = list(ROOT.glob("*.html")) + [p for d in ROOT.iterdir() if d.is_dir() and d.name not in ("assets", "src", "tools", "examples") for p in d.glob("*.html")]
    pages = [p for p in pages if ".__probe" not in p.name]        # transient copies made by tools/verify.py
    ids = {}
    texts = {}
    for p in pages:
        t = p.read_text(encoding="utf-8")
        texts[p] = t
        ids[p] = set(re.findall(r'\sid="([^"]+)"', t))
        # headings get ids at runtime from the toc builder; step/sec sections are explicit, so those anchors are checkable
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
    check_only = "--check" in sys.argv
    for p in C.PHASES:
        assert "milestone" in p, f'phase {p["id"]} needs a milestone'
    assigned = [m for p in C.PHASES for m in p["modules"]]
    assert sorted(assigned) == sorted(C.STUDY_ORDER) == sorted(MOD), "phases/study order must cover every module exactly once"
    for m in MODS:
        for n in m["needs"]:
            if C.STUDY_ORDER.index(n) > C.STUDY_ORDER.index(m["id"]):
                err("curriculum", f'{m["id"]} needs {n}, but {n} comes later in STUDY_ORDER')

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
    diagrams = sum(len(i["ctx"].diagrams) for i in lesson_info.values())
    print(f"built {len(lesson_info)} lesson pages ({ready}/{total} ready), {len(MODS)} module pages, {diagrams} lesson diagrams")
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
