/* ==========================================================================
   AI Engineering Academy - page runtime
   Loaded after: curriculum.js (window.ACADEMY), highlight.js, mermaid, widgets.js
   Everything degrades gracefully: with JS off, pages are still readable and navigable.
   ========================================================================== */
(function () {
  'use strict';

  var doc = document;
  var root = doc.documentElement;
  var ROOT = root.getAttribute('data-root') || '.';
  var ACADEMY = window.ACADEMY || { modules: [], studyOrder: [], phases: [] };

  function $(sel, ctx) { return (ctx || doc).querySelector(sel); }
  function $$(sel, ctx) { return Array.prototype.slice.call((ctx || doc).querySelectorAll(sel)); }
  function el(tag, attrs, html) {
    var node = doc.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (html != null) node.innerHTML = html;
    return node;
  }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
  function url(path) { return ROOT + '/' + path; }

  /* ------------------------------------------------------------ storage */
  /* Each academy keeps its own progress (both share one website origin); copy any older shared progress once. */
  var PROGRESS_KEY = 'academy.progress.v1.ai';
  try { if (localStorage.getItem(PROGRESS_KEY) === null && localStorage.getItem('academy.progress.v1') !== null) localStorage.setItem(PROGRESS_KEY, localStorage.getItem('academy.progress.v1')); } catch (e) {}
  var store = {
    read: function () { try { return JSON.parse(localStorage.getItem(PROGRESS_KEY)) || {}; } catch (e) { return {}; } },
    write: function (obj) { try { localStorage.setItem(PROGRESS_KEY, JSON.stringify(obj)); } catch (e) { /* private mode */ } }
  };
  var Progress = {
    isDone: function (id) { return !!store.read()[id]; },
    set: function (id, done) {
      var p = store.read();
      if (done) p[id] = new Date().toISOString(); else delete p[id];
      store.write(p);
    },
    all: function () { return store.read(); },
    reset: function () { store.write({}); }
  };
  window.AcademyProgress = Progress;

  /* -------------------------------------------------------------- theme */
  function currentTheme() { return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'; }
  function setTheme(t) {
    root.setAttribute('data-theme', t);
    try { localStorage.setItem('academy.theme', t); } catch (e) { /* ignore */ }
    var btn = $('#theme-toggle');
    if (btn) btn.setAttribute('aria-label', 'Switch to ' + (t === 'dark' ? 'light' : 'dark') + ' theme');
    if (window.mermaid) { configureMermaid(); rerenderDiagrams(); }
    $$('[data-widget]').forEach(function (n) { n.dispatchEvent(new CustomEvent('themechange')); });
  }

  /* --------------------------------------------------------- code blocks */
  var LEVELS = {
    conceptual: 'Conceptual example',
    learning: 'Learning implementation',
    production: 'Production-style',
    antipattern: 'Anti-pattern: do not copy'
  };

  function highlightToLines(code, lang) {
    var html;
    try {
      html = (lang && window.hljs && hljs.getLanguage(lang))
        ? hljs.highlight(code, { language: lang, ignoreIllegals: true }).value
        : esc(code);
    } catch (e) { html = esc(code); }
    var open = [];
    return html.split('\n').map(function (line) {
      var prefix = open.join('');
      var stack = open.slice();
      var re = /<span[^>]*>|<\/span>/g, m;
      while ((m = re.exec(line))) { if (m[0] === '</span>') stack.pop(); else stack.push(m[0]); }
      open = stack;
      return prefix + line + '</span>'.repeat(stack.length);
    });
  }

  function parseRanges(spec) {
    var set = {};
    (spec || '').split(',').forEach(function (part) {
      part = part.trim(); if (!part) return;
      var m = part.match(/^(\d+)(?:-(\d+))?$/);
      if (!m) return;
      var a = +m[1], b = m[2] ? +m[2] : a;
      for (var i = a; i <= b; i++) set[i] = true;
    });
    return set;
  }

  function buildCodeBlock(block) {
    var pre = $('pre', block), code = $('code', pre);
    if (!code || block.getAttribute('data-built')) return;
    var raw = code.textContent.replace(/\n$/, '');
    var lang = block.getAttribute('data-lang');
    var hl = parseRanges(block.getAttribute('data-hl'));
    var marks = {};
    (block.getAttribute('data-marks') || '').split(',').forEach(function (p) {
      var m = p.trim().match(/^(\d+):(\d+)$/); if (m) marks[m[1]] = m[2];
    });
    var start = parseInt(block.getAttribute('data-start') || '1', 10) || 1;
    var out = highlightToLines(raw, lang).map(function (html, i) {
      var n = i + 1;                                   // hl / marks are relative to the excerpt shown
      var cls = 'code-line' + (hl[n] ? ' hl' : '');
      return '<span class="' + cls + '"><span class="ln">' + (start + i) + '</span>' + (html || ' ') +
        (marks[n] ? '<span class="mark">' + marks[n] + '</span>' : '') + '</span>';
    });
    code.innerHTML = out.join('');
    code.classList.add('hljs');
    if (block.hasAttribute('data-nonumbers')) block.classList.add('no-numbers');
    block.setAttribute('data-built', '1');
    var btn = $('.copy-btn', block);
    if (btn) btn.addEventListener('click', function () { copyText(raw, btn); });
  }

  function copyText(text, btn) {
    function done(ok) {
      var old = btn.textContent;
      btn.textContent = ok ? 'Copied' : 'Press Ctrl+C';
      setTimeout(function () { btn.textContent = old; }, 1400);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { fallback(); });
    } else { fallback(); }
    function fallback() {
      var ta = el('textarea'); ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
      doc.body.appendChild(ta); ta.select();
      var ok = false; try { ok = doc.execCommand('copy'); } catch (e) { /* ignore */ }
      doc.body.removeChild(ta); done(ok);
    }
  }

  /* Adjacent .code-block[data-tab] siblings become one tab set (e.g. Java | Python). */
  function buildTabs() {
    var blocks = $$('.code-block[data-tab]');
    var seen = [];
    blocks.forEach(function (b) {
      if (seen.indexOf(b) >= 0) return;
      var group = [b], next = b.nextElementSibling;
      while (next && next.classList.contains('code-block') && next.hasAttribute('data-tab')) { group.push(next); next = next.nextElementSibling; }
      group.forEach(function (g) { seen.push(g); });
      if (group.length < 2) return;
      var set = el('div', { 'class': 'tabset' });
      var list = el('div', { 'class': 'tab-list', role: 'tablist' });
      set.appendChild(list);
      b.parentNode.insertBefore(set, b);
      group.forEach(function (g, i) {
        var btn = el('button', { 'class': 'tab-btn', role: 'tab', 'aria-selected': i === 0 ? 'true' : 'false' }, esc(g.getAttribute('data-tab')));
        var panel = el('div', { 'class': 'tab-panel' + (i === 0 ? ' active' : ''), role: 'tabpanel' });
        panel.appendChild(g);
        list.appendChild(btn); set.appendChild(panel);
        btn.addEventListener('click', function () {
          $$('.tab-btn', list).forEach(function (x) { x.setAttribute('aria-selected', 'false'); });
          $$('.tab-panel', set).forEach(function (x) { x.classList.remove('active'); });
          btn.setAttribute('aria-selected', 'true'); panel.classList.add('active');
        });
      });
    });
  }

  /* ------------------------------------------------------------ mermaid */
  var diagramSeq = 0;

  function mermaidVars(dark) {
    return dark ? {
      background: '#151a2d', fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', fontSize: '15px',
      primaryColor: '#232a55', primaryTextColor: '#e9ecf8', primaryBorderColor: '#8d95ff',
      secondaryColor: '#16314a', secondaryTextColor: '#e9ecf8', secondaryBorderColor: '#38bdf8',
      tertiaryColor: '#1b2137', tertiaryTextColor: '#e9ecf8', tertiaryBorderColor: '#38426b',
      lineColor: '#9aa5cf', textColor: '#e9ecf8', mainBkg: '#232a55', nodeBorder: '#8d95ff', nodeTextColor: '#e9ecf8',
      clusterBkg: '#1b2137', clusterBorder: '#38426b', titleColor: '#e9ecf8', edgeLabelBackground: '#151a2d',
      actorBkg: '#232a55', actorBorder: '#8d95ff', actorTextColor: '#e9ecf8', actorLineColor: '#5a6596',
      signalColor: '#c4cbea', signalTextColor: '#e9ecf8', labelBoxBkgColor: '#1b2137', labelBoxBorderColor: '#5a6596', labelTextColor: '#e9ecf8',
      loopTextColor: '#e9ecf8', noteBkgColor: '#3a3320', noteTextColor: '#fde9b0', noteBorderColor: '#b99a3b',
      activationBkgColor: '#2b3470', activationBorderColor: '#8d95ff', sequenceNumberColor: '#0d111f',
      altBackground: '#1b2137', stateBkg: '#232a55', labelColor: '#e9ecf8', compositeBackground: '#1b2137', transitionColor: '#9aa5cf',
      pie1: '#8d95ff', pie2: '#38bdf8', pie3: '#4ade80', pie4: '#fbbf24', pie5: '#f87171', pie6: '#a78bfa'
    } : {
      background: '#ffffff', fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif', fontSize: '15px',
      primaryColor: '#eceeff', primaryTextColor: '#171c30', primaryBorderColor: '#4f46e5',
      secondaryColor: '#e0f4fa', secondaryTextColor: '#171c30', secondaryBorderColor: '#0891b2',
      tertiaryColor: '#f6f7fb', tertiaryTextColor: '#171c30', tertiaryBorderColor: '#cfd5e6',
      lineColor: '#5b6485', textColor: '#171c30', mainBkg: '#eceeff', nodeBorder: '#4f46e5', nodeTextColor: '#171c30',
      clusterBkg: '#f6f7fb', clusterBorder: '#cfd5e6', titleColor: '#171c30', edgeLabelBackground: '#ffffff',
      actorBkg: '#eceeff', actorBorder: '#4f46e5', actorTextColor: '#171c30', actorLineColor: '#9aa3c4',
      signalColor: '#434c68', signalTextColor: '#171c30', labelBoxBkgColor: '#f0f2f8', labelBoxBorderColor: '#9aa3c4', labelTextColor: '#171c30',
      loopTextColor: '#171c30', noteBkgColor: '#fff6d6', noteTextColor: '#4a3b00', noteBorderColor: '#e0b93a',
      activationBkgColor: '#dfe2ff', activationBorderColor: '#4f46e5', sequenceNumberColor: '#ffffff',
      altBackground: '#f0f2f8', stateBkg: '#eceeff', labelColor: '#171c30', compositeBackground: '#f6f7fb', transitionColor: '#5b6485',
      pie1: '#4f46e5', pie2: '#0891b2', pie3: '#16a34a', pie4: '#d97706', pie5: '#dc2626', pie6: '#7c3aed'
    };
  }

  function configureMermaid() {
    if (!window.mermaid) return;
    mermaid.initialize({
      startOnLoad: false, theme: 'base', securityLevel: 'strict',
      themeVariables: mermaidVars(currentTheme() === 'dark'),
      flowchart: { curve: 'basis', htmlLabels: true, useMaxWidth: true, padding: 12, nodeSpacing: 36, rankSpacing: 44 },
      sequence: { mirrorActors: false, useMaxWidth: true, wrap: true, width: 170, boxMargin: 8, messageMargin: 38, actorMargin: 46, noteMargin: 10 },
      state: { useMaxWidth: true }, gantt: { useMaxWidth: true }, er: { useMaxWidth: true }
    });
  }

  function renderDiagram(host) {
    if (!window.mermaid) return Promise.resolve();
    var src = host.getAttribute('data-src');
    if (!src) return Promise.resolve();
    var id = 'mmd-' + (++diagramSeq);
    return mermaid.render(id, src).then(function (res) {
      host.innerHTML = res.svg;
      host.setAttribute('data-state', 'done');
      sizeDiagram(host);
    }).catch(function (err) {
      host.setAttribute('data-state', 'error');
      host.innerHTML = '<div class="diagram-error">Diagram failed to render:\n' + esc(err && err.message ? err.message : err) + '</div>';
      var stray = doc.getElementById('d' + id); if (stray) stray.remove();
    });
  }

  /* Mermaid shrinks wide diagrams to fit, which makes text unreadable. Keep text at >= 72% of natural size;
     anything wider scrolls horizontally inside the figure (and can be zoomed in the lightbox). */
  function sizeDiagram(host) {
    var svg = $('svg', host); if (!svg) return;
    var vb = (svg.getAttribute('viewBox') || '').split(/[\s,]+/).map(Number);
    if (vb.length < 4 || !(vb[2] > 0)) return;
    var natural = vb[2], avail = host.clientWidth - 8;
    svg.style.maxWidth = 'none'; svg.style.height = 'auto';
    var w = avail > 0 ? Math.min(natural, Math.max(avail, natural * 0.72)) : natural;
    svg.style.width = Math.round(w) + 'px';
  }
  var resizeTimer;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () { $$('.mermaid[data-state="done"]').forEach(sizeDiagram); }, 150);
  });

  function rerenderDiagrams() {
    $$('.mermaid[data-state="done"]').forEach(function (h) { renderDiagram(h); });
  }

  function setupDiagrams() {
    var hosts = $$('.mermaid[data-src]');
    if (!hosts.length) return;
    if (!window.mermaid) {
      hosts.forEach(function (h) { h.innerHTML = '<div class="diagram-error">Mermaid library not loaded.</div>'; });
      return;
    }
    configureMermaid();
    var eager = location.hash === '#renderall';
    if (eager || !('IntersectionObserver' in window)) {
      hosts.reduce(function (p, h) { return p.then(function () { return renderDiagram(h); }); }, Promise.resolve())
        .then(function () { root.setAttribute('data-diagrams', 'ready'); });
      return;
    }
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { io.unobserve(e.target); renderDiagram(e.target); }
      });
    }, { rootMargin: '700px 0px' });
    hosts.forEach(function (h) { io.observe(h); });
  }

  /* ----------------------------------------------------------- lightbox */
  var lightbox;
  function setupLightbox() {
    $$('.diagram-body').forEach(function (body) {
      body.addEventListener('click', function () {
        var svg = $('svg', body); if (svg) openLightbox(svg, body.parentNode);
      });
    });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && lightbox && lightbox.classList.contains('open')) closeLightbox(); });
  }
  function openLightbox(svg, fig) {
    if (!lightbox) {
      lightbox = el('div', { 'class': 'lightbox', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Diagram viewer' },
        '<div class="lightbox-bar"><button class="icon-btn" data-z="out" aria-label="Zoom out">-</button>' +
        '<button class="icon-btn" data-z="in" aria-label="Zoom in">+</button>' +
        '<button class="icon-btn" data-z="fit">Fit</button><span class="lb-cap" style="flex:1;opacity:.85"></span>' +
        '<button class="icon-btn" data-z="close">Close (Esc)</button></div><div class="lightbox-stage"><div class="lightbox-sheet"></div></div>');
      doc.body.appendChild(lightbox);
      lightbox.addEventListener('click', function (e) {
        var z = e.target.getAttribute && e.target.getAttribute('data-z');
        if (z === 'close' || e.target.classList.contains('lightbox-stage')) return closeLightbox();
        if (z) lightbox.zoom(z);
      });
    }
    var sheet = $('.lightbox-sheet', lightbox);
    sheet.innerHTML = '';
    var clone = svg.cloneNode(true);
    clone.removeAttribute('style'); clone.removeAttribute('width'); clone.removeAttribute('height');
    sheet.appendChild(clone);
    var vb = (svg.getAttribute('viewBox') || '0 0 800 400').split(/[\s,]+/).map(Number);
    var natural = vb[2] || 800, scale = 1;
    function apply() { clone.style.width = Math.round(natural * scale) + 'px'; }
    function fit() { scale = Math.min(2.4, Math.max(0.4, (window.innerWidth - 120) / natural)); apply(); }
    lightbox.zoom = function (z) {
      if (z === 'in') scale *= 1.25; else if (z === 'out') scale /= 1.25; else fit();
      apply();
    };
    var cap = $('figcaption', fig); $('.lb-cap', lightbox).textContent = cap ? cap.textContent.slice(0, 140) : '';
    fit();
    lightbox.classList.add('open');
  }
  function closeLightbox() { lightbox.classList.remove('open'); }

  /* ---------------------------------------------------------- toc/scroll */
  function slugify(s) { return s.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 60); }

  function buildToc() {
    var holder = $('#toc-list'); if (!holder) return;
    var heads = $$('article .step > h2, article .step > h3, article .page-h2, article .page-h3');
    var used = {};
    var links = heads.map(function (h) {
      var id = h.id || slugify(h.textContent) || 'section';
      while (used[id] || (doc.getElementById(id) && doc.getElementById(id) !== h)) id += '-x';
      used[id] = true; h.id = id;
      var isSub = h.tagName === 'H3' || h.classList.contains('page-h3');
      var a = el('a', { href: '#' + id, 'class': isSub ? 'sub' : '' }, esc(h.textContent));
      holder.appendChild(a);
      return { a: a, h: h };
    });
    if (!links.length || !('IntersectionObserver' in window)) return;
    var visible = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) { visible[e.target.id] = e.isIntersecting; });
      var firstVisible = links.filter(function (l) { return visible[l.h.id]; })[0];
      if (firstVisible) {
        links.forEach(function (l) { l.a.classList.toggle('active', l === firstVisible); });
        var active = firstVisible.a, box = active.parentNode;
        if (box.scrollHeight > box.clientHeight) {
          var top = active.offsetTop - box.clientHeight / 2;
          box.scrollTop = top;
        }
      }
    }, { rootMargin: '-72px 0px -62% 0px' });
    links.forEach(function (l) { io.observe(l.h); });
  }

  function setupReadingProgress() {
    var bar = $('.reading-progress span'); if (!bar) return;
    function update() {
      var h = doc.documentElement;
      var max = h.scrollHeight - h.clientHeight;
      bar.style.width = (max > 0 ? Math.min(100, (h.scrollTop / max) * 100) : 0) + '%';
    }
    window.addEventListener('scroll', update, { passive: true }); update();
  }

  /* ------------------------------------------------------- progress UI */
  function refreshProgressUI() {
    var p = Progress.all();
    $$('.nav-item[data-lesson]').forEach(function (li) {
      li.classList.toggle('done', !!p[li.getAttribute('data-lesson')]);
    });
    var btn = $('#complete-btn');
    if (btn) {
      var id = btn.getAttribute('data-lesson'), done = !!p[id];
      btn.classList.toggle('done', done);
      btn.textContent = done ? 'Completed (click to undo)' : 'Mark this lesson complete';
    }
    renderDashboard(p);
  }

  /* Export / import progress as a JSON file, to move it between devices or keep a backup. */
  function setupBackup() {
    var anchor = $('.stats'); if (!anchor || !$('[data-dashboard]')) return;
    var bar = doc.createElement('div');
    bar.className = 'backup-bar';
    bar.style.cssText = 'display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:4px 0 20px';
    bar.innerHTML = '<button type="button" class="btn" data-backup="export">Export progress</button>' +
      '<button type="button" class="btn" data-backup="import">Import progress</button>' +
      '<input type="file" accept=".json,application/json" hidden>' +
      '<small class="backup-msg" style="opacity:.75">Progress is saved in this browser. Export it to move it to another device or keep a backup.</small>';
    anchor.parentNode.insertBefore(bar, anchor.nextSibling);
    var file = $('input[type=file]', bar), msg = $('.backup-msg', bar);
    $('[data-backup=export]', bar).addEventListener('click', function () {
      var data = { app: 'ai-backend-playbook', academy: 'ai', exported: new Date().toISOString(), progress: Progress.all() };
      var a = doc.createElement('a');
      a.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }));
      a.download = 'ai-academy-progress-' + data.exported.slice(0, 10) + '.json';
      doc.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
      msg.textContent = 'Exported ' + Object.keys(data.progress).length + ' completed items.';
    });
    $('[data-backup=import]', bar).addEventListener('click', function () { file.value = ''; file.click(); });
    file.addEventListener('change', function () {
      var f = file.files[0]; if (!f) return;
      f.text().then(function (txt) {
        var data = JSON.parse(txt), inc = data && data.progress;
        if (!inc || typeof inc !== 'object') throw new Error('not a progress file');
        if (data.academy && data.academy !== 'ai' && !confirm('This file is from the ' + data.academy + ' academy. Import it here anyway?')) return;
        var cur = Progress.all(), added = 0;
        Object.keys(inc).forEach(function (id) { if (!cur[id]) { cur[id] = inc[id]; added++; } });
        store.write(cur);
        refreshProgressUI();
        msg.textContent = 'Imported: ' + added + ' new completed items (merged, nothing removed).';
      }).catch(function () { msg.textContent = 'Could not read that file. Choose a progress file made with Export.'; });
    });
  }

  function setupComplete() {
    var btn = $('#complete-btn'); if (!btn) return;
    btn.addEventListener('click', function () {
      var id = btn.getAttribute('data-lesson');
      Progress.set(id, !Progress.isDone(id));
      refreshProgressUI();
    });
  }

  /* Checklists on the dashboard (Meridian stages, interview areas) use the same store as lessons. */
  function setupTracking() {
    $$('input[data-track]').forEach(function (box) {
      var id = box.getAttribute('data-track');
      box.checked = Progress.isDone(id);
      box.addEventListener('change', function () { Progress.set(id, box.checked); refreshProgressUI(); });
    });
  }

  var READY = {}, BYID = {};
  ACADEMY.modules.forEach(function (m) { m.lessons.forEach(function (l) { READY[l.id] = l.ready; BYID[l.id] = { m: m, l: l }; }); });

  function renderDashboard(p) {
    if (!$('[data-dashboard]')) return;
    var totalLessons = 0, readyTotal = 0, doneTotal = 0, hoursDone = 0, hoursAll = 0;
    ACADEMY.modules.forEach(function (m) {
      var done = 0;
      m.lessons.forEach(function (l) {
        totalLessons++; hoursAll += l.hours;
        if (l.ready) readyTotal++;
        if (p[l.id]) { done++; doneTotal++; hoursDone += l.hours; }
      });
    });
    /* one card per (module, phase) segment: it lists the lesson ids it covers */
    $$('[data-module-card][data-lessons]').forEach(function (card) {
      var ids = card.getAttribute('data-lessons').split(' ').filter(Boolean);
      var done = ids.filter(function (id) { return p[id]; }).length;
      var ready = ids.filter(function (id) { return READY[id]; }).length;
      var bar = $('.bar > span', card), label = $('.mc-progress', card);
      if (bar) bar.style.width = (ready ? Math.round(done / ids.length * 100) : 0) + '%';
      if (label) label.textContent = done + ' / ' + ids.length + ' done';
    });
    function set(id, v) { var n = doc.getElementById(id); if (n) n.textContent = v; }
    set('stat-done', doneTotal + ' / ' + totalLessons);
    set('stat-ready', readyTotal + ' / ' + totalLessons);
    set('stat-hours', Math.round(hoursDone) + ' h');
    var stages = ACADEMY.projectStages || [];
    set('stat-proj', stages.filter(function (s) { return p[s]; }).length + ' / ' + stages.length);
    $$('input[data-track]').forEach(function (box) { box.checked = !!p[box.getAttribute('data-track')]; });
    var bar = $('#overall-bar'); if (bar) bar.style.width = Math.round(doneTotal / totalLessons * 100) + '%';

    var next = null;
    (ACADEMY.sequence || []).some(function (id) {
      var e = BYID[id];
      if (e && e.l.ready && !p[id]) { next = { m: e.m, l: e.l }; return true; }
      return false;
    });
    var box = $('#continue-box');
    if (box && next) {
      box.classList.add('show');
      $('.cont-title', box).textContent = next.l.title;
      $('.cont-mod', box).textContent = 'Module ' + next.m.num + ' · ' + next.m.short;
      $('a', box).setAttribute('href', url(next.l.href));
      $('a', box).textContent = doneTotal ? 'Continue' : 'Start learning';
    } else if (box) { box.classList.remove('show'); }
  }

  /* ----------------------------------------------------------- palette */
  function setupSearch() {
    var btn = $('#search-btn');
    var palette;
    var lessons = [];
    ACADEMY.modules.forEach(function (m) {
      m.lessons.forEach(function (l) {
        lessons.push({ title: l.title, mod: 'Module ' + m.num + ' · ' + m.short, href: l.href, ready: l.ready, hay: (l.title + ' ' + l.covers + ' ' + m.title).toLowerCase() });
      });
    });
    function open() {
      if (!palette) {
        palette = el('div', { 'class': 'palette', role: 'dialog', 'aria-modal': 'true', 'aria-label': 'Search lessons' },
          '<div class="palette-box"><input type="search" placeholder="Search topics: e.g. gradient descent, attention, RAG, LoRA..." aria-label="Search">' +
          '<ul class="palette-results"></ul><div class="palette-foot">Enter to open · Esc to close</div></div>');
        doc.body.appendChild(palette);
        var input = $('input', palette), list = $('.palette-results', palette), sel = 0, shown = [];
        function render() {
          var q = input.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
          shown = lessons.filter(function (l) { return q.every(function (w) { return l.hay.indexOf(w) >= 0; }); }).slice(0, 40);
          if (sel >= shown.length) sel = 0;
          list.innerHTML = shown.length ? shown.map(function (l, i) {
            return '<li class="' + (i === sel ? 'sel' : '') + '" data-i="' + i + '"><span>' + esc(l.title) + '</span><small>' + esc(l.mod) + (l.ready ? '' : ' · planned') + '</small></li>';
          }).join('') : '<li class="empty">No matching topic</li>';
        }
        function go(i) { var l = shown[i]; if (l && l.ready) location.href = url(l.href); }
        input.addEventListener('input', function () { sel = 0; render(); });
        input.addEventListener('keydown', function (e) {
          if (e.key === 'ArrowDown') { sel = Math.min(shown.length - 1, sel + 1); render(); e.preventDefault(); }
          else if (e.key === 'ArrowUp') { sel = Math.max(0, sel - 1); render(); e.preventDefault(); }
          else if (e.key === 'Enter') { go(sel); }
        });
        list.addEventListener('click', function (e) { var li = e.target.closest('li[data-i]'); if (li) go(+li.getAttribute('data-i')); });
        palette.addEventListener('click', function (e) { if (e.target === palette) close(); });
        palette.render = render;
      }
      palette.classList.add('open'); $('input', palette).value = ''; palette.render(); $('input', palette).focus();
    }
    function close() { if (palette) palette.classList.remove('open'); }
    if (btn) btn.addEventListener('click', open);
    doc.addEventListener('keydown', function (e) {
      var typing = /input|textarea|select/i.test((e.target && e.target.tagName) || '');
      if ((e.key === 'k' && (e.metaKey || e.ctrlKey)) || (e.key === '/' && !typing)) { e.preventDefault(); open(); }
      else if (e.key === 'Escape') close();
    });
  }

  /* -------------------------------------------------------------- init */
  /* Link back to the playbook's front page (the folder above this academy). */
  function setupHome() {
    var bar = $('.topbar'); if (!bar || $('.home-link', bar)) return;
    var a = doc.createElement('a');
    a.className = 'icon-btn home-link';
    a.href = ROOT + '/../index.html';
    a.title = 'Back to the AI & Backend Playbook home page';
    a.setAttribute('aria-label', 'Home page');
    a.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/></svg><span>Home</span>';
    var brand = $('.brand', bar);
    bar.insertBefore(a, brand || bar.firstChild);
  }

  function init() {
    setupHome();
    var tbtn = $('#theme-toggle');
    if (tbtn) tbtn.addEventListener('click', function () { setTheme(currentTheme() === 'dark' ? 'light' : 'dark'); });
    var sbtn = $('#sidebar-toggle');
    if (sbtn) sbtn.addEventListener('click', function () { doc.body.classList.toggle('nav-open'); });
    var sidebar = $('.sidebar');
    if (sidebar) sidebar.addEventListener('click', function (e) { if (e.target.closest('a')) doc.body.classList.remove('nav-open'); });
    var cbtn = $('#code-toggle');
    if (cbtn) cbtn.addEventListener('click', function () {
      var dark = root.getAttribute('data-code') === 'dark';
      if (dark) root.removeAttribute('data-code'); else root.setAttribute('data-code', 'dark');
      try { localStorage.setItem('academy.code', dark ? '' : 'dark'); } catch (e) { /* ignore */ }
      cbtn.setAttribute('aria-pressed', dark ? 'false' : 'true');
    });
    if (cbtn) cbtn.setAttribute('aria-pressed', root.getAttribute('data-code') === 'dark' ? 'true' : 'false');

    $$('.code-block').forEach(buildCodeBlock);
    buildTabs();
    setupDiagrams();
    setupLightbox();
    buildToc();
    setupReadingProgress();
    setupComplete();
    setupBackup();
    setupTracking();
    setupSearch();
    refreshProgressUI();

    var W = window.AcademyWidgets || {};
    $$('[data-widget]').forEach(function (node) {
      var name = node.getAttribute('data-widget');
      if (W[name]) { try { W[name](node); } catch (e) { node.innerHTML = '<div class="diagram-error">Widget "' + esc(name) + '" failed: ' + esc(e.message) + '</div>'; } }
    });
    root.setAttribute('data-ready', '1');
  }

  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', init); else init();
})();
