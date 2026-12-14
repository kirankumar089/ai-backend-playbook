/* ==========================================================================
   Interactive widgets. Each is registered on window.AcademyWidgets and mounted
   by academy.js into <div data-widget="name"> (emitted by the <widget name=".."/> tag).
   Widgets are teaching tools: they must show a mechanism, not decorate.
   ========================================================================== */
(function () {
  'use strict';
  var W = (window.AcademyWidgets = window.AcademyWidgets || {});

  function h(tag, cls, html) { var n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; }
  function fmtTime(ns) {
    var units = [['d', 86400e9], ['h', 3600e9], ['min', 60e9], ['s', 1e9], ['ms', 1e6], ['µs', 1e3], ['ns', 1]];
    for (var i = 0; i < units.length; i++) {
      if (ns >= units[i][1]) {
        var v = ns / units[i][1];
        return (v >= 100 ? Math.round(v) : v >= 10 ? v.toFixed(0) : v.toFixed(1).replace(/\.0$/, '')) + ' ' + units[i][0];
      }
    }
    return ns + ' ns';
  }
  function humanScaled(ns) {                         // 1 ns -> 1 second
    var s = ns, units = [['years', 31557600], ['days', 86400], ['hours', 3600], ['minutes', 60], ['seconds', 1]];
    for (var i = 0; i < units.length; i++) {
      if (s >= units[i][1]) { var v = s / units[i][1]; return (v >= 10 ? Math.round(v) : v.toFixed(1).replace(/\.0$/, '')) + ' ' + units[i][0]; }
    }
    return s.toFixed(1) + ' seconds';
  }

  /* ------------------------------------------------ latency-scale */
  W['latency-scale'] = function (root) {
    var rows = [
      ['One CPU cycle (3 GHz)', 0.3, 'The CPU\'s heartbeat'],
      ['L1 cache read', 1, 'On the CPU core itself'],
      ['L2 cache read', 4, 'Still on the chip'],
      ['Main memory (RAM) read', 100, 'Off the chip, over the memory bus'],
      ['Fast SSD random read', 100e3, 'Flash storage, via the operating system'],
      ['Round trip inside one data centre', 500e3, 'A network call to another server nearby'],
      ['Spinning disk seek', 10e6, 'A physical arm moving'],
      ['Round trip across a continent', 150e6, 'Speed of light in fibre sets the floor']
    ];
    var scaled = false;
    root.innerHTML = '<p>Real values are order-of-magnitude figures that vary by hardware. Toggle the scale to feel the gaps: if <strong>one nanosecond lasted one second</strong>, how long would each operation take you?</p>' +
      '<div class="controls"><button type="button" class="primary" data-mode="real">Real time</button><button type="button" data-mode="human">If 1 ns = 1 second</button></div><div class="ls-rows"></div>' +
      '<p class="readout ls-note"></p>';
    var box = root.querySelector('.ls-rows'), note = root.querySelector('.ls-note');
    var maxLog = Math.log10(150e6) + 1;
    function draw() {
      box.innerHTML = '';
      rows.forEach(function (r) {
        var pct = Math.max(2, ((Math.log10(Math.max(r[1], 0.3)) + 0.6) / (maxLog + 0.6)) * 100);
        var row = h('div', '', '<div style="display:flex;justify-content:space-between;gap:12px;font-size:.9rem;margin-top:12px"><span><strong>' + r[0] + '</strong> <span style="color:var(--text-3)">· ' + r[2] + '</span></span>' +
          '<span style="font-family:var(--font-mono);font-weight:700;white-space:nowrap">' + (scaled ? humanScaled(r[1]) : fmtTime(r[1])) + '</span></div>' +
          '<div class="bar" style="margin-top:5px"><span style="width:' + pct + '%"></span></div>');
        box.appendChild(row);
      });
      note.textContent = scaled
        ? 'In this scale a RAM read is about 100 seconds, but a read from the other side of a continent takes about 5 years. Bars use a log scale; the real ratio between the first and last row is about 500 million to 1.'
        : 'Bars are on a logarithmic scale: each step to the right is ten times more. The last row is roughly 500 million times the first.';
    }
    root.querySelectorAll('[data-mode]').forEach(function (b) {
      b.addEventListener('click', function () {
        scaled = b.getAttribute('data-mode') === 'human';
        root.querySelectorAll('[data-mode]').forEach(function (x) { x.classList.toggle('primary', x === b); });
        draw();
      });
    });
    draw();
  };

  /* ------------------------------------------------ race-sim */
  W['race-sim'] = function (root) {
    var state;
    function reset() {
      state = { shared: 0, a: { pc: 0, reg: null }, b: { pc: 0, reg: null }, log: [] };
    }
    var OPS = ['READ shared into register', 'ADD 1 to register', 'WRITE register back to shared'];
    root.innerHTML = '<p>Two threads each run <code>count++</code> once. The shared counter starts at <strong>0</strong>, so the correct result is <strong>2</strong>. <code>count++</code> is really three machine steps. Advance either thread one step at a time, or load a preset order, and watch what happens.</p>' +
      '<div class="controls"><button type="button" data-p="safe">Preset: A finishes, then B</button><button type="button" data-p="race">Preset: interleaved (the bug)</button><button type="button" data-p="reset">Reset</button></div>' +
      '<div class="cols-3 rs-grid"></div><p class="readout rs-log" style="min-height:3.2em"></p><p class="rs-verdict" style="font-weight:700"></p>';
    var grid = root.querySelector('.rs-grid'), logEl = root.querySelector('.rs-log'), verdict = root.querySelector('.rs-verdict');

    function stepThread(t) {
      var th = state[t]; if (th.pc >= 3) return false;
      if (th.pc === 0) th.reg = state.shared;
      else if (th.pc === 1) th.reg = th.reg + 1;
      else state.shared = th.reg;
      state.log.push('Thread ' + t.toUpperCase() + ': ' + OPS[th.pc] + (th.pc === 0 ? ' (reads ' + th.reg + ')' : th.pc === 1 ? ' (register is now ' + th.reg + ')' : ' (shared is now ' + state.shared + ')'));
      th.pc++; return true;
    }
    function threadCard(t) {
      var th = state[t], items = OPS.map(function (op, i) {
        var cls = i < th.pc ? 'color:var(--c-green);font-weight:700' : i === th.pc ? 'color:var(--accent);font-weight:700' : 'color:var(--text-3)';
        return '<li style="' + cls + ';margin:.2rem 0">' + (i < th.pc ? '✓ ' : i === th.pc ? '▶ ' : '') + op + '</li>';
      }).join('');
      return '<div class="card"><h4>Thread ' + t.toUpperCase() + '</h4><ul style="list-style:none;padding:0;margin:0 0 8px;font-size:.88rem">' + items + '</ul>' +
        '<p style="font-size:.86rem">Register: <code>' + (th.reg === null ? '-' : th.reg) + '</code></p>' +
        '<button type="button" data-t="' + t + '"' + (th.pc >= 3 ? ' disabled' : '') + '>Run next step</button><p></p></div>';
    }
    function draw() {
      grid.innerHTML = threadCard('a') +
        '<div class="card" style="text-align:center"><h4>Shared counter (in RAM)</h4><div style="font-size:2.6rem;font-weight:800;font-family:var(--font-mono)">' + state.shared + '</div><p style="font-size:.82rem;color:var(--text-3)">both threads read and write this one location</p></div>' +
        threadCard('b');
      logEl.textContent = state.log.length ? state.log.slice(-4).join('\n') : 'No steps run yet.';
      logEl.style.whiteSpace = 'pre-wrap';
      var done = state.a.pc >= 3 && state.b.pc >= 3;
      verdict.textContent = done ? (state.shared === 2 ? 'Result 2: correct this time. The order happened to be safe.' : 'Result ' + state.shared + ', expected 2: one increment was LOST. Both threads read 0 before either wrote back.') : '';
      verdict.style.color = done ? (state.shared === 2 ? 'var(--c-green)' : 'var(--c-red)') : '';
      grid.querySelectorAll('button[data-t]').forEach(function (b) { b.addEventListener('click', function () { stepThread(b.getAttribute('data-t')); draw(); }); });
    }
    function play(order) { reset(); order.split('').forEach(function (t) { stepThread(t); }); draw(); }
    root.querySelectorAll('[data-p]').forEach(function (b) {
      b.addEventListener('click', function () {
        var p = b.getAttribute('data-p');
        if (p === 'safe') play('aaabbb'); else if (p === 'race') play('abbaab'); else { reset(); draw(); }
      });
    });
    reset(); draw();
  };

  /* ------------------------------------------------ pool-sim */
  W['pool-sim'] = function (root) {
    root.innerHTML = '<p>A server with a fixed pool of worker threads receives requests. Each request holds a thread for its <em>service time</em> (mostly waiting on a database). Change the numbers and watch where the system breaks. The simulation is deterministic: requests arrive at perfectly even intervals, <strong>which is the best case</strong>; real traffic is burstier.</p>' +
      '<div class="cols-2">' +
      '<div><label>Worker threads: <strong data-o="threads">20</strong><input type="range" min="1" max="100" value="20" data-i="threads"></label>' +
      '<label>Arrival rate: <strong data-o="rate">150</strong> requests/s<input type="range" min="10" max="1000" step="10" value="150" data-i="rate"></label></div>' +
      '<div><label>Service time: <strong data-o="svc">100</strong> ms<input type="range" min="10" max="1000" step="10" value="100" data-i="svc"></label>' +
      '<label>Queue capacity: <strong data-o="queue">50</strong> waiting requests<input type="range" min="0" max="500" step="10" value="50" data-i="queue"></label></div></div>' +
      '<div class="controls"><button type="button" data-preset="ok">Healthy</button><button type="button" data-preset="slow">Database gets slow (10x)</button><button type="button" data-preset="spike">Traffic spike</button></div>' +
      '<div class="readout ps-out" style="line-height:1.9"></div><div class="bar" style="height:14px;margin-top:12px"><span class="ps-util" style="width:0"></span></div><p style="font-size:.8rem;color:var(--text-3);margin:4px 0 0">Bar: thread utilisation</p><p class="ps-verdict" style="font-weight:700;margin-top:12px"></p>';
    var inputs = {};
    root.querySelectorAll('[data-i]').forEach(function (i) { inputs[i.getAttribute('data-i')] = i; i.addEventListener('input', run); });
    var out = root.querySelector('.ps-out'), util = root.querySelector('.ps-util'), verdict = root.querySelector('.ps-verdict');

    function simulate(threads, rate, svcMs, qCap) {
      var horizon = 10, dt = 1 / rate, svc = svcMs / 1000;
      var free = new Array(threads).fill(0);                // time at which each thread becomes free
      var queue = [], waits = [], accepted = 0, rejected = 0, busy = 0, t = 0;
      var n = Math.floor(horizon * rate);
      for (var i = 0; i < n; i++) {
        t = i * dt;
        // drain queue onto any thread that has become free before t
        free.sort(function (a, b) { return a - b; });
        while (queue.length && free[0] <= t) {
          var arr = queue.shift(), start = Math.max(free[0], arr);
          waits.push(start - arr); free[0] = start + svc; busy += svc; free.sort(function (a, b) { return a - b; });
        }
        free.sort(function (a, b) { return a - b; });
        if (free[0] <= t) { waits.push(0); free[0] = t + svc; busy += svc; accepted++; }
        else if (queue.length < qCap) { queue.push(t); accepted++; }
        else rejected++;
      }
      while (queue.length) {                                 // finish what is queued
        free.sort(function (a, b) { return a - b; });
        var a2 = queue.shift(), s2 = Math.max(free[0], a2); waits.push(s2 - a2); free[0] = s2 + svc; busy += svc;
      }
      waits.sort(function (a, b) { return a - b; });
      var p95 = waits.length ? waits[Math.floor(waits.length * 0.95)] : 0;
      var avg = waits.length ? waits.reduce(function (x, y) { return x + y; }, 0) / waits.length : 0;
      return { n: n, accepted: accepted, rejected: rejected, avgWait: avg * 1000, p95Wait: p95 * 1000, util: Math.min(1, busy / (threads * horizon)), p95Total: p95 * 1000 + svcMs };
    }

    function run() {
      var v = {}; Object.keys(inputs).forEach(function (k) { v[k] = +inputs[k].value; root.querySelector('[data-o="' + k + '"]').textContent = v[k]; });
      var cap = v.threads / (v.svc / 1000);                  // requests/s the pool can finish: threads / service time
      var r = simulate(v.threads, v.rate, v.svc, v.queue);
      out.innerHTML = 'Capacity = threads ÷ service time = <strong>' + Math.round(cap) + ' req/s</strong> &nbsp;vs&nbsp; arriving <strong>' + v.rate + ' req/s</strong><br>' +
        'Threads needed (Little\'s Law: rate × service time) = <strong>' + (v.rate * v.svc / 1000).toFixed(1) + '</strong><br>' +
        'Over 10 s: ' + r.n + ' requests → <strong>' + r.rejected + ' rejected</strong> (' + Math.round(r.rejected / r.n * 100) + '%)<br>' +
        'Waiting in queue: average <strong>' + Math.round(r.avgWait) + ' ms</strong>, 95th percentile <strong>' + Math.round(r.p95Wait) + ' ms</strong> &nbsp;→ user sees ~<strong>' + Math.round(r.p95Total) + ' ms</strong> at p95';
      util.style.width = Math.round(r.util * 100) + '%';
      if (r.rejected > 0) { verdict.style.color = 'var(--c-red)'; verdict.textContent = 'Overloaded: the queue is full, so requests are being rejected. More queue would only delay the failure and make latency worse. The fix is more capacity or a shorter service time.'; }
      else if (r.p95Wait > v.svc) { verdict.style.color = 'var(--c-amber)'; verdict.textContent = 'Nothing is rejected yet, but requests wait longer than they take to run. The system is saturated and one hiccup will tip it over.'; }
      else { verdict.style.color = 'var(--c-green)'; verdict.textContent = 'Healthy: capacity exceeds arrivals and requests rarely wait.'; }
    }
    var presets = { ok: { threads: 20, rate: 150, svc: 100, queue: 50 }, slow: { threads: 20, rate: 150, svc: 1000, queue: 50 }, spike: { threads: 20, rate: 400, svc: 100, queue: 50 } };
    root.querySelectorAll('[data-preset]').forEach(function (b) {
      b.addEventListener('click', function () { var p = presets[b.getAttribute('data-preset')]; Object.keys(p).forEach(function (k) { inputs[k].value = p[k]; }); run(); });
    });
    run();
  };

  /* ------------------------------------------------ ticket-lab
     The same arithmetic as examples/m01/rule_vs_learned.py, in the browser, using the model that script trains
     (assets/js/ticket-model.js, exported by examples/m01/export_widget_model.py). Synthetic data. */
  W['ticket-lab'] = function (root) {
    var M = window.TICKET_MODEL;
    if (!M) { root.innerHTML = '<div class="diagram-error">ticket-model.js not loaded.</div>'; return; }
    var KEYWORDS = ['urgent', 'asap', 'critical', 'emergency', 'immediately'];
    function words(t) {                       // mirrors words() in the Python: lower-case, ":" and "," become spaces, distinct words
      var seen = {}, out = [];
      t.toLowerCase().replace(/[:,]/g, ' ').split(/\s+/).forEach(function (w) { if (w && !seen[w]) { seen[w] = 1; out.push(w); } });
      return out;
    }
    function esc(x) { return String(x).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }
    var presets = [
      ['the whole site is down', 'An emergency that never says so'],
      ['not urgent but how do I reset my password', 'Says "urgent", is not'],
      ['our checkout page is borked, customers cannot pay', 'Words the model has mostly never seen'],
      ['URGENT: please add a dark mode option', 'A shouting request for a feature'],
      ['everything is on fire', 'Nothing it knows at all'],
      ['the whole site is down, not urgent', 'The rule and the model agree, for different reasons']
    ];
    root.innerHTML = '<p>Type a support ticket, or pick one. Two programs judge it. The <strong>rule</strong> was written by a person: it looks for five keywords. The <strong>learned model</strong> was found by counting words in 800 labelled tickets (the same one <code>rule_vs_learned.py</code> trains). All tickets are synthetic.</p>' +
      '<div class="controls tl-presets"></div>' +
      '<label>Ticket text<input class="tl-input" type="text" value="the whole site is down" style="width:100%;padding:9px 11px;border:1px solid var(--border-strong);border-radius:8px;background:var(--surface);color:var(--text);font:inherit"></label>' +
      '<div class="cols-2 tl-verdicts" style="margin-top:14px"></div>' +
      '<p style="font-size:.86rem;color:var(--text-3);margin:.2rem 0 .4rem">How the learned model reached its score: it starts at the bias, then adds the weight of every distinct word it knows. A word it has never seen adds nothing.</p>' +
      '<div class="readout tl-trace" style="line-height:1.75"></div>';
    var input = root.querySelector('.tl-input'), verd = root.querySelector('.tl-verdicts'), trace = root.querySelector('.tl-trace');
    var pbox = root.querySelector('.tl-presets');
    presets.forEach(function (p) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = p[0].length > 30 ? p[0].slice(0, 28) + '…' : p[0]; b.title = p[1];
      b.addEventListener('click', function () { input.value = p[0]; run(); }); pbox.appendChild(b);
    });
    function card(title, verdict, detail, urgent) {
      var c = urgent ? 'var(--c-red)' : 'var(--c-green)';
      return '<div class="card"><h4>' + title + '</h4><p style="font-size:1.25rem;font-weight:800;margin:.2rem 0;color:' + c + '">' + (urgent ? 'URGENT' : 'not urgent') + '</p><p style="font-size:.86rem;margin:0">' + detail + '</p></div>';
    }
    function run() {
      var ws = words(input.value), hit = ws.filter(function (w) { return KEYWORDS.indexOf(w) >= 0; });
      var rows = [], total = M.bias, unknown = [];
      ws.forEach(function (w) { if (M.weights.hasOwnProperty(w)) { total += M.weights[w]; rows.push([w, M.weights[w]]); } else unknown.push(w); });
      rows.sort(function (a, b) { return Math.abs(b[1]) - Math.abs(a[1]); });
      var ruleUrgent = hit.length > 0, modelUrgent = total > 0;
      verd.innerHTML = card('Hand-written rule', '', hit.length ? 'Found keyword: <code>' + hit.map(esc).join('</code>, <code>') + '</code>' : 'None of the five keywords appear.', ruleUrgent) +
        card('Learned model', '', 'Score <code>' + (total >= 0 ? '+' : '') + total.toFixed(2) + '</code> (urgent if above 0). It knows ' + rows.length + ' of the ' + ws.length + ' distinct words.', modelUrgent);
      var lines = ['bias                       ' + (M.bias >= 0 ? '+' : '') + M.bias.toFixed(2)];
      rows.forEach(function (r) { lines.push(('"' + r[0] + '"').padEnd(26) + (r[1] >= 0 ? '+' : '') + r[1].toFixed(2)); });
      if (unknown.length) lines.push('never seen, adds 0:         ' + unknown.map(function (w) { return '"' + w + '"'; }).join(' '));
      lines.push('-'.repeat(34)); lines.push('total'.padEnd(26) + (total >= 0 ? '+' : '') + total.toFixed(2));
      trace.style.whiteSpace = 'pre'; trace.textContent = lines.join('\n');
    }
    input.addEventListener('input', run); run();
  };
})();
