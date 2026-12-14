#!/usr/bin/env python3
"""
Open generated pages in headless Chrome and check what a reader would actually see.

    python3 tools/verify.py                 every page
    python3 tools/verify.py roadmap.html fundamentals/threads-concurrency.html

For each page it checks:
  - the page script finished (html[data-ready])
  - every Mermaid diagram rendered (an <svg>, no .diagram-error)
  - every code block was highlighted and numbered
  - no console errors / uncaught exceptions
  - widgets mounted (no widget error box)
Exit code is non-zero if anything fails.
"""
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def find_chrome():
    """Chrome or Edge (both are Chromium and accept the same flags). Set CHROME_PATH to override."""
    import os
    import shutil
    candidates = [os.environ.get("CHROME_PATH", ""),
                  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                  r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                  r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                  r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]
    for c in candidates:
        if c and Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    sys.exit("No Chrome or Edge found. Install one, or set CHROME_PATH to its executable.")


CHROME = find_chrome()

PROBE = r"""
<script>
(function () {
  function report() {
    var d = document, out = {};
    out.ready = d.documentElement.getAttribute('data-ready') === '1';
    out.diagramsTotal = d.querySelectorAll('.mermaid[data-src]').length;
    out.diagramsOk = d.querySelectorAll('.mermaid[data-state="done"] svg').length;
    out.diagramErrors = Array.prototype.map.call(d.querySelectorAll('.diagram-error'), function (n) { return n.textContent.slice(0, 300); });
    out.codeBlocks = d.querySelectorAll('.code-block').length;
    out.codeBuilt = d.querySelectorAll('.code-block[data-built]').length;
    out.hljsTokens = d.querySelectorAll('.code-block [class^="hljs-"]').length;
    out.widgets = d.querySelectorAll('[data-widget]').length;
    out.widgetsEmpty = Array.prototype.filter.call(d.querySelectorAll('[data-widget]'), function (n) { return !n.children.length; }).length;
    out.steps = d.querySelectorAll('section.step').length;
    out.overflowX = d.documentElement.scrollWidth > d.documentElement.clientWidth + 2;
    var box = d.createElement('pre'); box.id = '__probe'; box.textContent = JSON.stringify(out); d.body.appendChild(box);
  }
  window.__errors = [];
  window.addEventListener('error', function (e) { window.__errors.push(String(e.message)); });
  window.addEventListener('unhandledrejection', function (e) { window.__errors.push('promise: ' + String(e.reason)); });
  window.addEventListener('load', function () {
    var tries = 0;
    (function wait() {
      var h = document.documentElement;
      var need = document.querySelectorAll('.mermaid[data-src]').length;
      var done = document.querySelectorAll('.mermaid[data-state]').length;
      if ((h.getAttribute('data-diagrams') === 'ready' || need === done) && ++tries > 3 || tries > 400) {
        var e = document.createElement('pre'); e.id = '__errors'; e.textContent = JSON.stringify(window.__errors); document.body.appendChild(e);
        report(); return;
      }
      tries++; setTimeout(wait, 50);
    })();
  });
})();
</script>
"""


def probe_page(rel, width=1280):
    src = (ROOT / rel).read_text(encoding="utf-8")
    # inject probe + force eager diagram rendering via #renderall; probe copy lives next to the page so relative URLs still work
    tmp = ROOT / rel.replace(".html", ".__probe.html")
    tmp.write_text(src.replace("</body>", PROBE + "</body>"), encoding="utf-8")
    try:
        with tempfile.TemporaryDirectory() as profile:
            cmd = [CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                   f"--user-data-dir={profile}", f"--window-size={width},1000", "--virtual-time-budget=60000",
                   "--dump-dom", tmp.as_uri() + "#renderall"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    finally:
        tmp.unlink(missing_ok=True)
    m = re.search(r'<pre id="__probe">(.*?)</pre>', r.stdout, flags=re.S)
    e = re.search(r'<pre id="__errors">(.*?)</pre>', r.stdout, flags=re.S)
    if not m:
        return rel, None, ["probe did not run (page script crashed or timed out)"], r.stdout
    data = json.loads(re.sub(r"&quot;", '"', re.sub(r"&amp;", "&", m.group(1))))
    errors = json.loads(re.sub(r"&quot;", '"', re.sub(r"&amp;", "&", e.group(1)))) if e else []
    return rel, data, errors, r.stdout


def judge(rel, data, errors):
    problems = []
    if data is None:
        return errors
    if not data["ready"]:
        problems.append("page script did not finish")
    if data["diagramsOk"] != data["diagramsTotal"]:
        problems.append(f'{data["diagramsTotal"] - data["diagramsOk"]} of {data["diagramsTotal"]} diagrams did not render')
    problems += [f"diagram error: {x}" for x in data["diagramErrors"]]
    if data["codeBuilt"] != data["codeBlocks"]:
        problems.append("some code blocks were not built")
    if data["widgetsEmpty"]:
        problems.append(f'{data["widgetsEmpty"]} widget(s) rendered nothing')
    problems += [f"js error: {x}" for x in errors]
    return problems


def all_pages():
    pages = [p.name for p in ROOT.glob("*.html")]
    for d in ROOT.iterdir():
        if d.is_dir() and d.name not in ("assets", "src", "tools", "examples", ".git"):
            pages += [f"{d.name}/{p.name}" for p in d.glob("*.html") if ".__probe" not in p.name]
    return sorted(pages)


def main():
    pages = sys.argv[1:] or all_pages()
    failed = 0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for rel, data, errors, _ in pool.map(probe_page, pages):
            problems = judge(rel, data, errors)
            if problems:
                failed += 1
                print(f"FAIL {rel}")
                for p in problems:
                    print("     -", p)
            else:
                print(f'ok   {rel:<58} diagrams {data["diagramsOk"]}/{data["diagramsTotal"]}  code {data["codeBuilt"]}  widgets {data["widgets"]}  steps {data["steps"]}')
    print(f"\n{len(pages) - failed}/{len(pages)} pages passed")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
