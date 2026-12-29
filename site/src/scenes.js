// One scene fills the screen at a time. The address says which, and long explanations wait in sheets.
(() => {
  const $ = id => document.getElementById(id), M = LAB.moves, C = LAB.content, A = M.at;
  const n = (x, d = 0) => Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const still = LAB.still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  LAB.tall = () => matchMedia('(max-width:760px),(max-aspect-ratio:1/1)').matches;    // the same line site.css draws
  const ORDER = ['evening', 'match', 'fleet', 'drivers', 'borders', 'proof'], NAME = ['Evening', 'Match', 'Fleet', 'Drivers', 'Borders', 'Proof'], PANELS = ['add', 'map', 'move', 'steer'];
  const OLD = { missed: 'evening', boundary: 'match', sure: 'fleet', one: 'drivers', move: 'drivers/move', edge: 'borders', habits: 'borders', model: 'evening', real: 'proof', built: 'proof', status: 'proof' };
  const on = LAB.on = {};                              // on[name]() runs whenever that scene, panel or sheet appears
  let now = null, panel = 'add';

  function show(scene, p) {
    for (const s of ORDER) $(s).hidden = s !== scene;
    if (p) panel = p;
    for (const q of PANELS) { $('p-' + q).hidden = q !== panel; $('subs').querySelector(`[data-p=${q}]`).setAttribute('aria-pressed', q === panel); }
    for (const a of document.querySelectorAll('.top a')) a.getAttribute('href') === '#' + scene ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current');
    const k = ORDER.indexOf(scene), q = scene === 'drivers' ? PANELS.indexOf(panel) : -1, more = q >= 0 && q < 3;
    $('next').href = more ? '#drivers/' + PANELS[q + 1] : '#' + (ORDER[k + 1] || 'evening');
    $('next').textContent = more ? { map: 'Pick a place', move: 'Move them', steer: 'Steer them' }[PANELS[q + 1]] : NAME[k + 1] || 'Start again';
    document.body.dataset.scene = scene; scrollTo(0, 0);
    on[scene]?.(); if (scene === 'drivers') on[panel]?.();
  }
  function go(first) {
    let [s, p] = (OLD[location.hash.slice(1)] || location.hash.slice(1)).split('/'); if (!ORDER.includes(s)) s = 'evening'; if (!PANELS.includes(p)) p = s === 'drivers' && now !== 'drivers' ? 'add' : null;
    for (const d of document.querySelectorAll('dialog[open]')) d.close();
    const swap = () => show(s, p), fwd = ORDER.indexOf(s) >= ORDER.indexOf(now); document.documentElement.dataset.way = fwd ? 'on' : 'back';
    if (first !== true && document.startViewTransition && !still) document.startViewTransition(swap).finished.catch(() => {}); else swap();
    now = s;
  }
  LAB.go = go;
  addEventListener('hashchange', go);
  $('subs').onclick = e => { const p = e.target.dataset.p; if (p) location.hash = 'drivers/' + p; };
  addEventListener('keydown', e => {
    if (e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]') || /INPUT|SELECT/.test(e.target.tagName) || e.target.closest?.('svg')) return;
    if (e.key === 'ArrowRight' && now !== 'proof') location.hash = $('next').getAttribute('href');
    if (e.key === 'ArrowLeft') { const q = PANELS.indexOf(panel); if (now === 'drivers' && q) location.hash = 'drivers/' + PANELS[q - 1]; else if (now !== 'evening') location.hash = ORDER[ORDER.indexOf(now) - 1]; }
  });

  // ---------- sheets ----------
  LAB.open = id => { const d = $(id); if (!d.open) d.showModal(); d.scrollTop = 0; on[id]?.(); };
  for (const d of document.querySelectorAll('dialog')) {
    const b = Object.assign(document.createElement('button'), { className: 'shut', innerHTML: '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 4l12 12M16 4L4 16"/></svg>' }); b.setAttribute('aria-label', 'Close'); b.onclick = () => d.close(); d.prepend(b);
    d.onclick = e => { if (e.target !== d) return; const r = d.getBoundingClientRect(); if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) d.close(); };
  }
  document.addEventListener('click', e => { const b = e.target.closest?.('[data-open]'); if (b) LAB.open(b.dataset.open); });

  // Counts from what is shown to the new value. Short, and always ends on the exact number.
  const ticks = new WeakMap();
  const tick = LAB.tick = (el, to, fmt = v => n(v), ms = 450) => {
    const from = ticks.get(el)?.v ?? 0, t0 = performance.now(), me = { v: from }; ticks.set(el, me);
    if (still || from === to) { me.v = to; el.textContent = fmt(to); return; }
    (function step(t) { if (ticks.get(el) !== me) return; const f = Math.min(1, Math.max(0, t - t0) / ms), e = 1 - (1 - f) ** 3; me.v = f < 1 ? from + (to - from) * e : to; el.textContent = fmt(me.v); if (f < 1) requestAnimationFrame(step); })(t0);
  };

  // ---------- you dispatch: six riders, six cars ----------
  const RA = [0, 0, 0, 1, 1, 1], CA = [1, 0, 0, 0, 0, 1];
  const L = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2], [1, 3], [2, 0], [2, 1], [2, 2], [2, 3], [3, 2], [3, 3], [3, 4], [3, 5], [4, 3], [4, 4], [4, 5], [5, 4], [5, 5]];
  const same = ([r, c]) => RA[r] === CA[c], CUT = L.filter(l => !same(l)).length, WORD = ['None', 'One', 'Two', 'Three', 'Four', 'Five', 'Six'];
  function solve(links) {                              // the most pairs possible: own[car] = rider
    const own = Array(6).fill(-1), go = (r, seen) => links.some(([a, c]) => a === r && !seen.has(c) && (seen.add(c), own[c] < 0 || go(own[c], seen)) && (own[c] = r, true));
    for (let r = 0; r < 6; r++) go(r, new Set());
    return own;
  }
  let mode = 'pool', keep = L, own = Array(6).fill(-1), pick = null, note = '', helped = false; const cuts = [];
  const got = () => own.filter(r => r >= 0).length, best = () => solve(keep).filter(r => r >= 0).length;
  function setup(m) {
    mode = m; pick = null; note = ''; helped = false; for (const k of ['pool', 'app', 'random']) $('t-' + k).setAttribute('aria-pressed', k === m);
    keep = m === 'app' ? L.filter(same) : L; own = Array(6).fill(-1);
    if (m === 'random') { keep = L.map(l => [Math.random(), l]).sort((a, b) => a[0] - b[0]).slice(CUT).map(x => x[1]); own = solve(keep); cuts.push(got()); }
    paint(); words();
  }
  function tap(kind, i) {
    if (mode === 'random') return; note = '';
    if (!pick || pick[0] === kind) {
      if (kind === 'r' && own.includes(i)) own[own.indexOf(i)] = -1; else if (kind === 'c' && own[i] >= 0) own[i] = -1;
      pick = pick && pick[1] === i ? null : [kind, i];
    } else {
      const r = kind === 'r' ? i : pick[1], c = kind === 'c' ? i : pick[1];
      if (keep.some(l => l[0] === r && l[1] === c)) { if (own.includes(r)) own[own.indexOf(r)] = -1; own[c] = r; pick = null; }
      else note = L.some(l => l[0] === r && l[1] === c) ? 'That car is on the other app.' : 'That car is too far away.';
    }
    paint(); words();
  }
  function words() {
    const g = got(), b = best(), done = g === b, act = $('g-act');
    act.textContent = mode === 'random' ? 'Cut again' : done ? mode === 'pool' ? 'Split the apps' : 'Cut at random' : 'Show me';
    if (mode === 'pool') { $('g-head').textContent = done ? 'All six get a car.' : g ? `${WORD[g]} of six.` : 'You dispatch.'; $('g-say').textContent = note || (done ? 'Any rider can use any car nearby.' : g >= 4 && !pick ? 'Stuck? Tap a rider again to free their car.' : pick ? 'Now tap a car on one of their lines.' : 'Tap a rider, then a car. Can all six get one?'); }
    if (mode === 'app') { $('g-head').textContent = done ? 'Four is the limit.' : g ? `${WORD[g]} of six.` : 'Same six. Two apps.'; $('g-say').textContent = note || (done ? 'Free cars are right there, on the wrong app.' : 'Now each car only takes its own colour. Try again.'); }
    if (mode === 'random') { const k = cuts.length, a = cuts.reduce((x, y) => x + y) / k; $('g-head').textContent = `${WORD[g]} of six this time.`; $('g-say').textContent = `Same number of links cut, but at random. ${k > 1 ? `Your ${k} cuts average ${n(a, 1)}. ` : ''}Cut by app, it is always 4.`; }
  }
  $('g-act').onclick = () => { if (mode === 'random') setup('random'); else if (got() === best()) setup(mode === 'pool' ? 'app' : 'random'); else { own = solve(keep); pick = null; note = ''; paint(); words(); } };
  for (const k of ['pool', 'app', 'random']) $('t-' + k).onclick = () => setup(k);
  function paint() {
    const s = $('game'), w = s.clientWidth, h = s.clientHeight; if (!w) return;
    const flat = w > h * 1.15, u = flat ? w : h, v = flat ? h : w, q = Math.min(30, u / 6 * .3), at = (side, i) => { const a = Math.min(u, 1080), p = (u - a) / 2 + (flat ? 0 : 26) + (a - (flat ? 0 : 26)) * (i + .5) / 6, o = side ? v - q - (flat ? 12 : v * .16) : q + (flat ? 30 : v * .16); return flat ? [p, o] : [o, p]; };
    const live = l => pick && (pick[0] === 'r' ? l[0] === pick[1] : l[1] === pick[1]), ink = a => mode !== 'app' ? 'var(--ink)' : `var(--${a ? 'red' : 'blue'})`;
    if (!s.dataset.ready) {
      s.dataset.ready = 1;
      s.innerHTML = L.map(() => '<path class="ln"/>').join('') + RA.map((_, i) => `<g class="node" data-k="r" data-i="${i}" tabindex="0" role="button"><circle class="hit"/><circle class="nb"/></g>`).join('') + CA.map((_, i) => `<g class="node" data-k="c" data-i="${i}" tabindex="0" role="button"><circle class="hit"/><rect class="nb"/></g>`).join('') + '<text class="h"></text><text class="h"></text>';
      s.onclick = e => { const g = e.target.closest('.node'); if (g) tap(g.dataset.k, +g.dataset.i); };
      s.onkeydown = e => { const g = e.target.closest('.node'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); tap(g.dataset.k, +g.dataset.i); } };
    }
    s.querySelectorAll('.ln').forEach((p, i) => { const l = L[i], a = at(0, l[0]), b = at(1, l[1]), ok = keep.includes(l), m = own[l[1]] === l[0]; p.setAttribute('d', `M${a}L${b}`); p.setAttribute('class', 'ln' + (m ? ' m' : ok ? live(l) ? ' on' : '' : ' x')); p.style.stroke = m ? ink(RA[l[0]]) : ''; });
    s.querySelectorAll('.node').forEach(g => {
      const r = g.dataset.k === 'r', i = +g.dataset.i, [x, y] = at(r ? 0 : 1, i), b = g.querySelector('.nb'), has = r ? own.includes(i) : own[i] >= 0, col = ink(r ? RA[i] : CA[i]), me = pick && pick[0] === g.dataset.k && pick[1] === i, ask = pick && pick[0] !== g.dataset.k && keep.some(l => live(l) && l[r ? 0 : 1] === i);
      g.setAttribute('class', 'node' + (me ? ' me' : '') + (ask ? ' ask' : '')); g.setAttribute('aria-pressed', !!me); g.style.transformOrigin = `${x}px ${y}px`;
      g.setAttribute('aria-label', `${r ? 'Rider' : 'Car'} ${i + 1}${mode !== 'app' ? '' : (r ? RA : CA)[i] ? ', red app' : ', blue app'}${has ? ', matched' : ''}`);
      const hit = g.querySelector('.hit'); hit.setAttribute('cx', x); hit.setAttribute('cy', y); hit.setAttribute('r', Math.max(24, q * 1.25));
      if (r) { b.setAttribute('cx', x); b.setAttribute('cy', y); b.setAttribute('r', q * .82); b.style.fill = has ? col : 'var(--paper)'; } else for (const [k, z] of [['x', x - q * .82], ['y', y - q * .82], ['width', q * 1.64], ['height', q * 1.64], ['rx', q * .22]]) b.setAttribute(k, z);
      b.style.stroke = col; if (!r) b.style.fill = col;
    });
    const [t, z] = s.querySelectorAll('.h'), a = at(0, 0), b = at(1, 0); t.textContent = 'Riders'; z.textContent = 'Cars';
    for (const [e, p] of [[t, a], [z, b]]) { e.setAttribute('x', flat ? p[0] - q - 14 : p[0]); e.setAttribute('y', flat ? p[1] + 5 : p[1] - q - 14); e.setAttribute('text-anchor', flat ? 'end' : 'middle'); }
  }
  on.match = paint; setup('pool');
  new ResizeObserver(paint).observe($('game'));       // the words above can take one line or two

  // ---------- rides lost at each fleet size, one ring per ride ----------
  const U = M.sure, K = Object.keys(U.fleets).map(Number), TOP = Math.max(...K.map(k => U.fleets[k].rides)), PEAK = K.find(k => U.fleets[k].rides === TOP);
  let size = PEAK, shown = 0, want = 0, raf = 0, seenFleet = false;
  function crowd() {
    const c = $('crowd'), w = c.clientWidth, h = c.clientHeight, d = Math.min(2, devicePixelRatio || 1), N = Math.round(TOP); if (!w) return;
    if (c.width !== Math.round(w * d) || c.height !== Math.round(h * d)) { c.width = Math.round(w * d); c.height = Math.round(h * d); }
    let rows = 1, s = 0; for (let r = 1; r < 60; r++) { const q = Math.min(h / r, w / Math.ceil(N / r)); if (q > s) { s = q; rows = r; } }
    const g = c.getContext('2d'), cols = Math.ceil(N / rows), r = s * .34, x0 = Math.max(0, w - cols * s) / 2 * (w > 700 ? 0 : 1), y0 = (h - rows * s) / 2; g.setTransform(d, 0, 0, d, 0, 0); g.clearRect(0, 0, w, h); g.strokeStyle = LAB.Island.ink('ink');
    for (let i = 0; i < N; i++) { const f = shown === want ? +(i < Math.round(want)) : Math.max(0, Math.min(1, (shown - i) / 14)); g.globalAlpha = .13 + .87 * f; g.lineWidth = Math.max(1.2, r * (.18 + .3 * f)); g.beginPath(); g.arc(x0 + s * (Math.floor(i / rows) + .5), y0 + s * (i % rows + .5), r * (.8 + .2 * f), 0, 7); g.stroke(); }
    g.globalAlpha = 1;
  }
  function run() { cancelAnimationFrame(raf); if (still) { shown = want; return crowd(); } (function step() { shown += (want - shown) * .16; if (Math.abs(want - shown) < .4) shown = want; crowd(); if (shown !== want) raf = requestAnimationFrame(step); })(); }
  function curve() {
    const s = $('f-curve'), w = s.clientWidth, h = s.clientHeight, b = h - 24, X = k => 14 + (w - 28) * (k - K[0]) / (K.at(-1) - K[0]), Y = v => b - v / TOP * (b - 14), line = K.map((k, i) => (i ? 'L' : 'M') + X(k) + ' ' + Y(U.fleets[k].rides)).join(''); if (!w) return;
    s.innerHTML = `<path d="${line}L${X(K.at(-1))} ${b}L${X(K[0])} ${b}Z" fill="var(--land)"/><path d="${line}" fill="none" stroke="var(--ink)" stroke-width="3" stroke-linejoin="round"/>` + K.filter(k => w > 600 || k % 2000 === 0).map(k => `<text x="${k === K[0] ? 0 : k === K.at(-1) ? w : X(k)}" y="${h - 4}" text-anchor="${k === K[0] ? 'start' : k === K.at(-1) ? 'end' : 'middle'}" class="${k === size ? 't' : ''}">${n(k)}</text>`).join('')
      + `<g class="head" style="transform:translate(${X(size)}px,${Y(U.fleets[size].rides)}px)"><path d="M0 0V${b - Y(U.fleets[size].rides)}" stroke="var(--red)" stroke-width="3"/><circle r="13" fill="var(--red)" stroke="var(--paper)" stroke-width="4"/></g>`;
  }
  function fleet(k) {
    size = k; $('f-size').value = k; const q = U.fleets[k], miss = 100 - U.fit[k].served_share * 100; want = q.rides; tick($('f-rides'), q.rides, v => n(v), 300);
    $('f-size').setAttribute('aria-valuetext', `${n(k)} cars, ${n(q.rides)} rides lost`);
    $('f-say').innerHTML = `<b>With ${n(k)} cars.</b> ${k <= 3000 ? 'Every car is busy, so sharing them changes little.' : k <= 8000 ? 'A free car is often on the other app.' : 'A spare car is usually close, on either app.'}`;
    curve(); run();
  }
  $('f-size').oninput = e => { seenFleet = true; fleet(+e.target.value); };
  on.fleet = () => {
    curve(); crowd(); if (seenFleet || still) return fleet(size);
    seenFleet = true; let i = 0; (function step() { if (i && +$('f-size').value !== K[i - 1] || now !== 'fleet') return; fleet(K[i++]); if (K[i - 1] !== PEAK) setTimeout(step, 260); })();   // one sweep from few cars to the peak
  };

  // ---------- ten new drivers: guess, then see ----------
  let af = M.middle, guess = null;
  const T10 = f => { const q = A[f].ten, o = Math.round(q.own), g = Math.round(q.net); return { o, g, rest: o - g }; };
  $('a-size').innerHTML = M.sizes.map(f => `<button data-f="${f}" aria-pressed="${f === af}">${n(f)} cars</button>`).join('');
  $('a-size').onclick = e => { const f = +e.target.dataset.f; if (!f) return; af = f; for (const b of $('a-size').children) b.setAttribute('aria-pressed', +b.dataset.f === f); if (guess === null) guess = -1; ten(); };
  function ten() {
    const { o, g, rest } = T10(af), done = guess !== null;
    $('p-add').dataset.done = done;
    $('a-head').textContent = done ? `${g === 1 ? 'Only 1 more ride' : g < o / 2 ? `Only ${g} more rides` : `${g} more rides`} for the city.` : `Ten new drivers make ${o} trips. How many are extra rides for the city?`;
    $('a-say').textContent = done ? `${guess > 0 ? `You said ${guess}. ` : ''}Other cars now make ${rest} fewer trips.` : 'Tap a dot to guess.';
    const box = $('a-dots'); while (box.children.length < o) { const b = document.createElement('button'), i = box.children.length + 1; b.textContent = i; b.style.setProperty('--i', i); b.onclick = () => { if (guess === null) { guess = i; ten(); } }; b.onpointerenter = () => { if (guess === null) [...box.children].forEach((x, k) => x.classList.toggle('hov', k < i)); }; box.append(b); }
    while (box.children.length > o) box.lastChild.remove();
    [...box.children].forEach((b, i) => { b.className = done ? i < g ? 'new' : 'was' : ''; b.setAttribute('aria-label', done ? i < g ? 'Extra ride' : 'Taken from another car' : `Guess ${i + 1}`); b.disabled = done; });
  }
  on.add = ten;

  // ---------- ten predictions ----------
  const mark = { yes: '<circle cx="20" cy="20" r="17" fill="currentColor"/>', no: '<circle cx="20" cy="20" r="14.5" fill="none" stroke="currentColor" stroke-width="5"/>', half: '<circle cx="20" cy="20" r="14.5" fill="none" stroke="currentColor" stroke-width="5"/><path d="M20 3a17 17 0 000 34z" fill="currentColor"/>' };
  const kind = t => t[3] === 'yes' && t[2].includes('did not hold') ? 'half' : t[3];
  $('ten').innerHTML = C.tests.map((t, i) => `<button data-i="${i}" aria-label="${i + 1}. ${t[0]}. ${t[1]}"><svg viewBox="0 0 40 40" aria-hidden="true">${mark[kind(t)]}</svg></button>`).join('');
  function card(i) { const t = C.tests[i]; [...$('ten').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i)); $('ten-card').innerHTML = `<b>${kind(t) === 'half' ? 'Held, but not with 5,000 cars' : t[0]}</b><strong>${t[1]}</strong><p>${t[2]}</p>`; }
  $('ten').onclick = e => { const b = e.target.closest('button'); if (b) card(+b.dataset.i); };
  card(C.tests.findIndex(t => t[3] === 'no'));

  // ---------- what is real ----------
  $('real-seg').innerHTML = ['On record', 'Worked out', 'Simulated'].map((t, i) => `<button data-i="${i}">${t}</button>`).join('');
  const ledger = i => { [...$('real-seg').children].forEach((b, k) => b.setAttribute('aria-pressed', k === i)); $('ledger').innerHTML = `<ul class="plain">${C.ledger[i][1].map(([a, b]) => `<li><strong>${a}</strong> ${b}</li>`).join('')}</ul>`; };
  $('real-seg').onclick = e => { if (e.target.dataset.i) ledger(+e.target.dataset.i); }; ledger(0);
  for (const k of ['part', 'open']) $(k).innerHTML = C[k].map(x => `<li>${x}</li>`).join('');

  addEventListener('resize', () => { clearTimeout(paint.w); paint.w = setTimeout(() => { on[now]?.(); if (now === 'drivers') on[panel]?.(); document.querySelectorAll('dialog[open]').forEach(d => on[d.id]?.()); }, 120); });
  LAB.repaint = () => { if (now === 'fleet') crowd(); };
  LAB.now = () => now;
  go(true);                                            // the map joins in once its data has loaded
})();
