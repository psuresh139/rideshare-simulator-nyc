(async () => {
  const $ = id => document.getElementById(id), C = LAB.content, NONE = 65535;
  const n = (x, d = 0) => x.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = x => (x > 0 ? '+' : x < 0 ? '−' : '') + n(Math.abs(x));
  const clock = (t, sec) => { const s = Math.floor(t) + 57600, p = v => String(v).padStart(2, '0'); return p(s / 3600 | 0) + ':' + p((s / 60 | 0) % 60) + (sec ? ':' + p(s % 60) : ''); };
  const esc = s => String(s).replace(/[&<>"]/g, c => `&#${c.charCodeAt(0)};`);
  const press = (on, ...ids) => ids.forEach(id => $(id).setAttribute('aria-pressed', id === on));
  const still = matchMedia('(prefers-reduced-motion:reduce)').matches;
  const icon = { yes: '<circle cx="11" cy="11" r="10" fill="currentColor"/>', no: '<circle cx="11" cy="11" r="8.5" fill="none" stroke="currentColor" stroke-width="3"/>', half: '<circle cx="11" cy="11" r="8.5" fill="none" stroke="currentColor" stroke-width="3"/><path d="M11 2.5a8.5 8.5 0 000 17z" fill="currentColor"/>' };

  // ---------- parts that need no data ----------
  $('cases').innerHTML = C.cases.map(([id, w]) => `<button data-id="${id}">${w}</button>`).join('');
  $('tests').innerHTML = C.tests.map(([r, q, v, k]) => `<div><svg viewBox="0 0 22 22" aria-hidden="true">${icon[k]}</svg><b>${r}</b><strong>${q}</strong><span>${v}</span></div>`).join('');
  for (const k of ['done', 'part', 'open']) $(k).innerHTML = C[k].map(x => `<li>${x}</li>`).join('');
  const gpu = [['One graph', .60, 1.10], ['64 graphs', 146.9, 49.2], ['Whole city', 3918, 94.4]];
  const w = v => Math.max(2, Math.log10(v / .3) / Math.log10(3918 / .3) * 100) + '%', ms = v => v < 10 ? n(v, 2) : n(v);
  const bars = `<div class="gpu" role="img" aria-label="Median time, CPU against GPU">${gpu.map(([l, c, g]) => `<div><span>${l}</span><span><i class="c" style="--w:${w(c)}"></i><i style="--w:${w(g)}"></i><span class="v"><em>${ms(c)}</em> ms CPU, <em>${ms(g)}</em> ms GPU</span></span></div>`).join('')}<span>Bars use a log scale. Hollow is CPU, solid is GPU.</span></div>`;
  $('work').innerHTML = C.work.map(p => `<li><div class="fig"><b>${p.fig}</b><span>${p.unit}</span></div><div><h3>${p.name}</h3><p>${p.what}</p></div><div><p>${p.hard}</p>${p.bars ? bars : ''}<small><b>${p.stack}</b><br>${p.path}</small></div></li>`).join('');
  // ---------- the evening ----------
  await LAB.world.init();
  const W = LAB.world, core = W.core, split = await W.get('split');
  const worlds = { split, pooled: null };
  let rule = 'split', t = 5400, playing = false, mix = 0, seen = true, last = 0, ink = {};
  const inks = () => { for (const k of ['blue', 'red', 'ink', 'paper', 'soft']) ink[k] = LAB.Island.ink(k); };
  inks();
  const missed = {};                                   // scored riders who gave up, in the order they did
  const misses = k => missed[k] ??= (() => { const v = worlds[k], a = []; core.scored.forEach((s, i) => { if (s && v.logCar[i] === NONE) a.push(i); }); return a.sort((x, y) => v._end[x] - v._end[y]); })();
  const NAMES = { 'Lower Manhattan': 261, 'Midtown': 186, 'Central Park': 43, 'Harlem': 42, 'Washington Heights': 244 };
  const rim = Object.values(W.zones).filter(z => z.eligible).flatMap(z => z.rings.flat());
  const places = I => {                                // names sit just off the Hudson shore
    const pts = I.up ? [] : rim.map(p => I.at(...p));
    $('places').innerHTML = I.up ? '' : Object.entries(NAMES).map(([name, z]) => {
      const x = Math.max(78, I.at(...W.zones[z].center)[0]), y = Math.min(...pts.filter(p => Math.abs(p[0] - x) < 60).map(p => p[1]));
      return x > I.w - 60 ? '' : `<span style="left:${x}px;top:${Math.max(12, y - 24)}px">${name}</span>`;
    }).join('');
  };
  const city = new LAB.Island($('city'), { onfit: places });
  city.draw = () => {
    const g = city.start(), v = worlds[rule] || split;
    city.cars(v, t, rule === 'split' ? [ink.blue, ink.red] : [ink.ink], mix);
    const m = misses(worlds[rule] ? rule : 'split'), old = [], fresh = [];
    for (const i of m) { const e = v._end[i]; if (e > t) break; (t - e < 90 ? fresh : old).push(i); }
    g.globalAlpha = .8; city.marks(old, false, city.r * 1.25, ink.ink); g.globalAlpha = 1; city.marks(fresh, false, city.r * 2.6, ink.ink);
    if (pick) { const [x, y] = city.at(...W.riderXY(pick)); g.beginPath(); g.arc(x, y, city.r * 4.5, 0, 7); g.lineWidth = 3; g.strokeStyle = ink.red; g.stroke(); }
    const c = W.counts(v, t);
    $('n-clock').textContent = clock(t); $('n-served').textContent = n(c.served); $('n-wait').textContent = n(c.waiting); $('n-miss').textContent = n(c.missed);
    const h = $('head'); if (h) h.setAttribute('transform', `translate(${X(t)} 0)`);
    $('scrub').value = t; $('scrub').setAttribute('aria-valuetext', `${clock(t)}, ${n(c.missed)} never got a car`);
  };
  let X = () => 0, pick = null;
  function curve() {                                   // waiting riders as ground, missed riders as line
    const s = $('curve'), wd = s.clientWidth, h = 112, b = h - 22, a = split.series, p = worlds.pooled?.series;
    X = v => (v - 3600) / 7800 * wd; const Y = v => b - v / 3300 * (b - 12);
    const path = (d, m = 1) => [...d].map((v, k) => (k ? 'L' : 'M') + X(3600 + 10 * k).toFixed(1) + ' ' + Y(v * m).toFixed(1)).join('');
    const now = rule === 'pooled' && p ? p : a, other = rule === 'pooled' ? a : p, end = d => d[d.length - 1];
    s.innerHTML = `<path d="${path(now.waiting)}L${wd} ${b}L0 ${b}Z" fill="var(--rule)"/>${other ? `<path d="${path(other.missed)}" fill="none" stroke="var(--soft)" stroke-width="1.5" stroke-dasharray="2 5"/>` : ''}
      <path d="${path(now.missed)}" fill="none" stroke="var(--ink)" stroke-width="3"/><path d="M0 ${b}H${wd}" stroke="var(--ink)"/>
      <text class="t" x="${wd}" y="${Y(end(now.missed)) - 9}" text-anchor="end">${n(end(now.missed))} never got a car</text><text x="${X(4300)}" y="${b - 8}">Waiting</text>
      ${[0, 1, 2, 3, 4].map(k => `<text x="${X(3600 + 1800 * k)}" y="${h - 3}" ${k ? 'text-anchor="middle"' : ''}>${clock(3600 + 1800 * k)}</text>`).join('')}
      <g id="head"><path d="M0 0V${b}" stroke="var(--red)" stroke-width="2.5"/><circle cy="${b}" r="6" fill="var(--red)"/></g>`;
  }
  const say = () => $('outcome').textContent = rule === 'split'
    ? 'Each car answers one app. By the end, 3,161 of 28,102 riders never got one.'
    : 'Same riders, same cars, one pool from 17:00. 1,385 people gain a ride, 1,167 lose theirs, and the city ends 218 ahead.';
  const key = () => $('key').innerHTML = (rule === 'split' ? [['blue', 'Cars on Uber'], ['red', 'Cars on Lyft']] : [['ink', 'Cars open to everyone']]).map(([c, l]) => `<li><i class="dot" style="--c:var(--${c})"></i>${l}</li>`).join('') + '<li><i class="dot no"></i>Gave up after ten minutes</li>' + (rule === 'split' ? '<li>Tap a ring to see why</li>' : '');
  async function setRule(k) {
    if (k === 'pooled' && !worlds.pooled) worlds.pooled = await W.get('pooled');
    rule = k; press('rule-' + k, 'rule-split', 'rule-pooled'); key(); say(); curve(); mix = still ? 1 : 0; wake();
  }
  $('rule-split').onclick = () => setRule('split'); $('rule-pooled').onclick = () => setRule('pooled');
  function play(on) { if (on && t >= 11400) t = 3600; playing = on; $('play').setAttribute('aria-label', on ? 'Pause' : 'Play'); $('play-icon').setAttribute('d', on ? 'M4 3h4v14H4zM12 3h4v14h-4z' : 'M5 3l12 7-12 7z'); wake(); }
  $('play').onclick = () => play(!playing);
  $('scrub').oninput = e => { t = +e.target.value; wake(); };
  let queued = false;
  const wake = () => { if (!queued) { queued = true; last = 0; requestAnimationFrame(frame); } };
  function frame(now) {
    queued = false; const dt = last ? Math.min(.1, (now - last) / 1000) : 0; last = now;
    if (mix < 1) mix = Math.min(1, mix + (dt || .016) * 2.5);
    if (playing) { t = Math.min(11400, t + dt * 60); if (t >= 11400) play(false); }
    city.draw();
    if ((playing || mix < 1) && seen) { queued = true; requestAnimationFrame(frame); }
  }
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; if (seen) wake(); }).observe($('city'));
  $('city').onclick = e => {                           // nearest ring within reach of a finger
    const b = $('city').getBoundingClientRect(), px = e.clientX - b.left, py = e.clientY - b.top, k = worlds[rule] ? rule : 'split'; let best = null, d = 24;
    for (const i of misses(k)) { if (worlds[k]._end[i] > t) break; if (!graphs[i]) continue; const [x, y] = city.at(...W.riderXY(i)), q = Math.hypot(x - px, y - py); if (q < d) { d = q; best = i; } }
    if (best !== null) { play(false); choose(best); $('missed').scrollIntoView(); }
  };

  // ---------- one missed rider: from streets to graph ----------
  const graphs = (await LAB.data.load('graphs')).meta.graphs;
  let morph = 1, scene = null;
  function carArc(c, at) {                             // where a car stood when this dispatch ran
    let p = null; for (let k = split._tripAt[c]; k < split._tripAt[c + 1]; k++) { const i = split._trips[k]; if (split.logT[i] < at) p = i; }
    return p === null ? [split.carArc[c], split.carFrac[c]] : [core.destArc[p], core.destFrac[p]];
  }
  function build(id) {
    const g = graphs[id], s = $('graph'), w = s.clientWidth, h = s.clientHeight, turn = (x, y) => LAB.Island.turn(x, y);
    const cars = new Map(g.c.map(c => { const [a, f] = carArc(c, g.t); return [c, { a, f, xy: turn(...W._.pointAt(a, f / NONE)) }]; }));
    const riders = new Map(g.r.map(r => [r, { xy: turn(...W.riderXY(r)) }]));
    const links = g.l.map(([r, c, eta, ok]) => { const k = cars.get(c), q = W.route(k.a, k.f, core.riderArc[r], core.riderFrac[r]), p = []; for (let i = 0; i < q.length; i += 2) p.push(turn(q[i], q[i + 1])); return { r, c, eta, ok, m: g.m.some(m => m[0] === r && m[1] === c), p: even(p, 28) }; });
    const all = [...riders.values(), ...cars.values()].map(v => v.xy).concat(...links.map(l => l.p));
    let a = Math.min(...all.map(p => p[0])), b = Math.max(...all.map(p => p[0])), c = Math.min(...all.map(p => p[1])), d = Math.max(...all.map(p => p[1]));
    const k = Math.min((w - 130) / Math.max(b - a, 380), (h - 80) / Math.max(d - c, 260)), mx = (a + b) / 2, my = (c + d) / 2, S = ([x, y]) => [(x - mx) * k + w / 2, (y - my) * k + h / 2];
    const col = (list, m, x) => list.forEach((v, i) => m.get(v).to = [x, 34 + (h - 50) * (i + .5) / list.length]);
    const order = [...g.r].sort((x, y) => (y === id) - (x === id)); if (order.length > 2) order.splice(Math.floor(order.length / 2), 0, order.shift());
    col(order, riders, w * (w < 500 ? .2 : .26)); const mean = v => { const l = links.filter(q => q.c === v); return l.reduce((q, z) => q + riders.get(z.r).to[1], 0) / (l.length || 1); };
    col([...g.c].sort((x, y) => mean(x) - mean(y)), cars, w * (w < 500 ? .74 : .74));
    for (const v of [...riders.values(), ...cars.values()]) v.from = S(v.xy);
    for (const l of links) { l.p = l.p.map(S); const u = riders.get(l.r).to, v = cars.get(l.c).to; l.q = l.p.map((_, i) => { const f = i / (l.p.length - 1); return [v[0] + (u[0] - v[0]) * f, v[1] + (u[1] - v[1]) * f]; }); }
    let st = ''; const P = core.linePts, L = core.lineStart;
    for (let l = 0; l < L.length - 1; l++) { let part = '', hit = false; for (let i = L[l]; i < L[l + 1]; i++) { const [x, y] = S(turn(P[2 * i] / 2, P[2 * i + 1] / 2)); if (x > -60 && x < w + 60 && y > -60 && y < h + 60) hit = true; part += (i === L[l] ? 'M' : 'L') + x.toFixed(0) + ' ' + y.toFixed(0); } if (hit) st += part; }
    const few = links.length <= 6, box = Math.min(22, (h - 50) / g.c.length * .72), app = v => v ? 'red' : 'blue';
    s.innerHTML = `<path class="st" d="${st}" style="stroke-width:${Math.max(2, Math.min(9, 14 * k))}"/><g class="cols"><text class="h" x="${w * (w < 500 ? .2 : .26)}" y="16" text-anchor="middle">Riders</text><text class="h" x="${w * .74}" y="16" text-anchor="middle">${g.c.length ? 'Cars' : 'No cars'}</text></g>`
      + links.map(l => `<path class="ln ${l.m ? 'm' : ''} ${l.ok ? '' : 'x'}"/>`).join('')
      + [...cars].map(([v]) => `<rect class="car" width="${box}" height="${box}" rx="${box / 6}" fill="var(--${app(split.carApp[v])})"/>`).join('')
      + [...riders].map(([v]) => { const got = g.m.some(m => m[0] === v), me = v === id; return `<circle class="rd" r="${me ? 13 : Math.min(11, (h - 50) / g.r.length * .38)}" fill="${got ? `var(--${app(core.riderApp[v])})` : 'var(--paper)'}" stroke="var(--${app(core.riderApp[v])})" stroke-width="${me ? 6 : 4}"/>`; }).join('')
      + (few ? links.map(l => `<text class="eta" text-anchor="middle">${l.eta} s</text>`).join('') : '') + '<text class="me">This rider</text>';
    scene = { s, w, h, riders, cars, links, id, box };
  }
  function even(p, m) {                                // resample a line to m equally spaced points
    const d = [0]; for (let i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
    const out = []; let j = 0; for (let i = 0; i < m; i++) { const q = d.at(-1) * i / (m - 1); while (j < p.length - 2 && d[j + 1] < q) j++; const f = d[j + 1] > d[j] ? (q - d[j]) / (d[j + 1] - d[j]) : 0; out.push([p[j][0] + (p[j + 1][0] - p[j][0]) * f, p[j][1] + (p[j + 1][1] - p[j][1]) * f]); }
    return out;
  }
  function pose(k) {
    const { s, riders, cars, links, id, box } = scene, e = k * k * (3 - 2 * k), mid = (a, b) => [a[0] + (b[0] - a[0]) * e, a[1] + (b[1] - a[1]) * e];
    s.querySelector('.st').style.opacity = 1 - e; s.querySelector('.cols').style.opacity = e;
    const R = [...riders], K = [...cars], T = s.querySelectorAll('.eta');
    s.querySelectorAll('.ln').forEach((el, i) => el.setAttribute('d', links[i].p.map((p, j) => (j ? 'L' : 'M') + mid(p, links[i].q[j]).map(v => v.toFixed(1)).join(' ')).join('')));
    T.forEach((el, i) => { const [x, y] = mid(links[i].p[14], links[i].q[14]); el.setAttribute('x', x); el.setAttribute('y', y - 9); });
    s.querySelectorAll('.car').forEach((el, i) => { const [x, y] = mid(K[i][1].from, K[i][1].to); el.setAttribute('x', x - box / 2); el.setAttribute('y', y - box / 2); });
    s.querySelectorAll('.rd').forEach((el, i) => { const [x, y] = mid(R[i][1].from, R[i][1].to); el.setAttribute('cx', x); el.setAttribute('cy', y); });
    const [x, y] = mid(riders.get(id).from, riders.get(id).to), l = s.querySelector('.me'), left = e > .5 && scene.w > 500; l.setAttribute('x', left ? x - 24 : x); l.setAttribute('y', left ? y + 5 : y + 34); l.setAttribute('text-anchor', left ? 'end' : 'middle');
  }
  let anim = 0;
  function view(to) {
    press(to ? 'g-graph' : 'g-street', 'g-graph', 'g-street'); cancelAnimationFrame(anim);
    if (still) { morph = to; return pose(to); }
    const from = morph, t0 = performance.now();
    (function step(now) { const f = Math.min(1, Math.max(0, now - t0) / 900); pose(morph = from + (to - from) * f); if (f < 1) anim = requestAnimationFrame(step); })(t0);
  }
  $('g-graph').onclick = () => view(1); $('g-street').onclick = () => view(0);
  async function choose(id) {
    pick = id; const g = graphs[id], z = W.zones[core.riderZone[id]]?.name;
    document.querySelectorAll('#cases button').forEach(b => b.setAttribute('aria-pressed', +b.dataset.id === id));
    const cars = k => k === 1 ? '1 car' : `${n(k)} cars`;
    $('g-title').textContent = g.first === 'h' ? `${n(g.fs)} riders could reach only ${cars(g.fn)}` : g.first === 'r' ? `${cars(g.rm)} in reach, ${g.rm === 1 ? 'and it was' : 'all'} on the other app` : 'No car could get there within eight minutes';
    $('g-sub').textContent = `Asked for ${core.riderApp[id] ? 'a Lyft' : 'an Uber'} in ${z} at ${clock(core.riderT[id], true)}. First dispatch at ${clock(g.t, true)}.${g.r.length < g.fs ? ` Showing ${g.r.length} of the ${g.fs}.` : ''}`;
    cancelAnimationFrame(anim); build(id); morph = 0; pose(0); wake();
    clearTimeout(choose.w); if (still) view(1); else { press('g-street', 'g-graph', 'g-street'); choose.w = setTimeout(() => view(1), 1100); }
    $('g-after').textContent = ''; const p = worlds.pooled ??= await W.get('pooled'); if (pick !== id) return;
    const r = W.rider(p, id, 11400); $('g-after').textContent = r.status === 'missed' ? 'With one pool from 17:00, this rider still misses out.' : `With one pool from 17:00, a car arrives after ${n(r.pickupT - core.riderT[id])} seconds.`;
    if (!curve.both) { curve.both = 1; curve(); }
  }
  $('cases').onclick = e => { const b = e.target.closest('button'); if (b) choose(+b.dataset.id); };

  // ---------- figures that need the packs ----------
  LAB.versus((await LAB.data.load('evidence')).meta); LAB.lessons.luck();
  const mi = LAB.moving(W), ei = LAB.edge(W);

  // ---------- ten more cars ----------
  let zone = '163', diff = null;
  const zi = new LAB.Island($('zones'), { street: .6, tint: id => id === zone ? .22 : 0 });
  zi.draw = () => { zi.start(); if (!diff) return; const r = Math.max(1.8, Math.min(3.4, 48 * zi.k)); zi.marks(diff.lost, false, r, ink.ink); zi.marks(diff.gained, true, r, ink.blue); };
  $('zone').innerHTML = Object.entries(W.zones).filter(([id]) => W.index['plus10-' + id]).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, z]) => `<option value="${id}">${esc(z.name)}</option>`).join('');
  async function add(id) {
    zone = $('zone').value = String(id); const v = await W.get('plus10-' + id), i = v.info; diff = W.diff(split, v); zi.paintBase(); zi.draw();
    $('z-now').innerHTML = [[n(i.ownTrips), 'Trips by the ten cars'], [n(i.gained), '<i class="dot" style="--c:var(--blue)"></i>Gained a ride'], [n(i.lost), '<i class="dot no"></i>Lost a ride'], [signed(i.gained - i.lost), 'Net for the city']].map(([a, b]) => `<div><dt>${b}</dt><dd>${a}</dd></div>`).join('');
  }
  $('zone').onchange = e => add(e.target.value);
  $('zones').onclick = e => { const b = $('zones').getBoundingClientRect(), id = W.zoneAt(...zi.back(e.clientX - b.left, e.clientY - b.top)); if (id && W.index['plus10-' + id]) add(id); };

  // ---------- start ----------
  key(); say(); curve(); await choose(10291); await add('163');
  addEventListener('resize', () => { clearTimeout(curve.w); curve.w = setTimeout(() => { curve(); build(pick); pose(morph); wake(); }, 150); });
  const theme = () => { inks(); city.paintBase(); zi.paintBase(); zi.draw(); mi.paintBase(); mi.draw(); ei.paintBase(); ei.draw(); wake(); };
  matchMedia('(prefers-color-scheme:dark)').addEventListener('change', theme); new MutationObserver(theme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  LAB.debug = { setRule, choose, add, view, play, set t(v) { t = v; wake(); }, city, frame: () => { const a = performance.now(); city.draw(); return performance.now() - a; } };
  if (!still) play(true); else wake();
  document.body.dataset.ready = 'true';
})().catch(e => { console.error(e); const p = Object.assign(document.createElement('p'), { className: 'err', textContent: 'The evening could not be loaded. ' + e.message }); document.querySelector('.map').prepend(p); });
