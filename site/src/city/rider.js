// One rider: the street, the matching graph lifted off it, the same rider under another rule, and the city.
(() => {
  const S = LAB.store, st = S.state, $ = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild; };
  const NS = 'http://www.w3.org/2000/svg', el = (n, a = {}, p) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); p && p.append(e); return e; };
  const NONE = 65535, LIMIT = 600, MILE = 1609.34;
  const RULES = [
    ['pooled', 'Pool both apps', 'either app could send any car'],
    ['half', 'Half the drivers on both apps', 'half the drivers worked for both apps'],
    ['cap600', 'Accept pickups up to 10 minutes', 'a car could be up to 10 minutes away'],
    ['batch30', 'Dispatch every 30 seconds', 'cars were sent out every 30 seconds'],
  ];
  const EXAMPLES = [
    [10291, 'Two riders, one car'], [10703, 'Two cars, both on the other app'], [10781, 'Blocked, then served'],
    [19710, 'A crowd of 21'], [11365, 'No car nearby'],
  ];
  const REASON = { h: 'Too few cars', r: 'Other app only', d: 'Too far' };
  const plural = (n, w) => `${LAB.fmt(n)} ${w}${n === 1 ? '' : 's'}`;
  const secs = s => s < 60 ? `${s} s` : `${Math.floor(s / 60)} min${s % 60 ? ` ${s % 60} s` : ''}`;
  const lerp = (a, b, u) => a + (b - a) * u, clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
  const phone = () => innerWidth < 720;

  let core, graphs, missed, byCar = new Map();
  let ui, panel, body, hit, live, svg, gGhost, gLinks, gNodes, gText;
  let cur = null, token = 0, saved = null, level = '', rule = null, self = false;
  let nodes = [], links = [], extra = null, goal = 0, focusNode = null, fateRoute = null, pathAlpha = 1, growAt = 0, timeTween = null, stopAt = null;
  let raf = 0, last = 0, drawn = false, slots = null, reveal = null, off = [];

  /* ---------- facts from the logs ---------- */
  function carLog(name, w) {
    if (!byCar.has(name)) {
      const m = new Map();
      for (let i = 0; i < w.logCar.length; i++) { const c = w.logCar[i]; if (c !== NONE) { const l = m.get(c); l ? l.push(i) : m.set(c, [i]); } }
      for (const l of m.values()) l.sort((a, b) => w.logT[a] - w.logT[b]);
      byCar.set(name, m);
    }
    return byCar.get(name);
  }
  // Where a car stands just before time t: the end of its last trip, or where its evening began.
  function carArc(w, c, t) {
    let at = null;
    for (const i of carLog(w.name, w).get(c) || []) { if (w.logT[i] >= t) break; at = i; }
    return at === null ? [w.carArc[c], w.carFrac[c]] : [core.destArc[at], core.destFrac[at]];
  }
  function routeTo(w, c, t, rider) {
    const [a, f] = carArc(w, c, t), r = LAB.world.route(a, f, core.riderArc[rider], core.riderFrac[rider]);
    const p = []; for (let i = 0; i < r.length; i += 2) p.push([r[i], r[i + 1]]);
    return p.length > 1 ? p : [p[0], p[0]];
  }
  const flat = p => Float32Array.from(p.flat());
  const length = p => { let d = 0; for (let i = 1; i < p.length; i++) d += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]); return d; };
  function resample(p, k = 28) {
    const d = [0]; for (let i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
    const out = []; let j = 1;
    for (let i = 0; i <= k; i++) {
      const s = d[d.length - 1] * i / k; while (j < p.length - 1 && d[j] < s) j++;
      const u = d[j] > d[j - 1] ? clamp((s - d[j - 1]) / (d[j] - d[j - 1])) : 0;
      out.push([lerp(p[j - 1][0], p[j][0], u), lerp(p[j - 1][1], p[j][1], u)]);
    }
    return out;
  }
  const fate = (w, i) => w.logCar[i] === NONE ? null : { car: w.logCar[i], at: w.logT[i], eta: w.logEta[i], wait: w.logT[i] + w.logEta[i] - core.riderT[i] };
  const zoneName = z => LAB.world.zones[z]?.name || 'outside Manhattan';
  const appName = a => a ? 'Lyft' : 'Uber';

  // Closest waiting car by road, whatever its app. Only used when nobody could reach the rider.
  function nearest(w, i, t) {
    const [x, y] = LAB.world.riderXY(i), near = [];
    for (let c = 0; c < w.nCars; c++) { const k = LAB.world.car(w, c, t); if (k.state === 'idle') near.push([Math.hypot(k.x - x, k.y - y), c]); }
    near.sort((a, b) => a[0] - b[0]);
    let best = null;
    for (const [d, c] of near.slice(0, 60)) {
      if (best && d > best.d) break;
      const pts = routeTo(w, c, t, i), len = length(pts);
      if (!best || len < best.d) best = { c, d: len, pts };
    }
    return best;
  }

  /* ---------- layout of the two columns ---------- */
  function order(g) {
    const mate = new Map(g.m), taken = new Set(g.m.map(m => m[1]));
    let rows = g.r.map(r => ({ r, c: mate.get(r) }));
    if (!g.m.length) return { rider: new Map(g.r.map((r, i) => [r, (i + .5) / g.r.length])), car: new Map(g.c.map((c, i) => [c, (i + .5) / g.c.length])), n: Math.max(g.r.length, g.c.length), rows };
    rows.push(...g.c.filter(c => !taken.has(c)).map(c => ({ c })));
    const E = g.l.map(([r, c]) => [r, c]);
    const cost = rs => {
      const R = new Map(), C = new Map(); rs.forEach((q, i) => { if (q.r !== undefined) R.set(q.r, i); if (q.c !== undefined) C.set(q.c, i); });
      const e = E.map(([r, c]) => [R.get(r), C.get(c)]); let k = 0;
      for (let i = 0; i < e.length; i++) { k += Math.abs(e[i][0] - e[i][1]) * .3; for (let j = 0; j < i; j++) if ((e[i][0] - e[j][0]) * (e[i][1] - e[j][1]) < 0) k++; }
      return k;
    };
    let best = cost(rows);
    for (let pass = 0, moved = true; moved && pass < 8; pass++) {
      moved = false;
      for (let i = 0; i < rows.length; i++) {
        let at = i, low = best; const rest = rows.filter((_, k) => k !== i);
        for (let j = 0; j < rows.length; j++) if (j !== i) { const c = cost([...rest.slice(0, j), rows[i], ...rest.slice(j)]); if (c < low - 1e-9) { low = c; at = j; } }
        if (at !== i) { const q = rows[i]; rest.splice(at, 0, q); rows = rest; best = low; moved = true; }
      }
    }
    // The row of this rider is taller, so its larger mark clears its neighbours.
    const tall = rows.map(q => q.r === cur.id ? 1.7 : 1), sum = tall.reduce((a, b) => a + b, 0), rider = new Map(), car = new Map();
    const f = i => (tall.slice(0, i).reduce((a, b) => a + b, 0) + tall[i] / 2) / sum;
    rows.forEach((q, i) => { if (q.r !== undefined) rider.set(q.r, f(i)); if (q.c !== undefined) car.set(q.c, f(i)); });
    return { rider, car, n: sum, rows };
  }
  function safe() {                    // part of the screen no panel covers
    const r = panel.hidden ? null : panel.getBoundingClientRect(), top = phone() ? 66 : 92;
    if (phone()) return { x0: 0, x1: innerWidth, y0: top, y1: r ? r.top : innerHeight };
    return { x0: 0, x1: r ? r.left : innerWidth, y0: top, y1: innerHeight - 32 };
  }
  function place() {
    if (!cur?.plan) return;
    const a = safe(), p = cur.plan, head = 40, H = a.y1 - a.y0 - head - 12, step = Math.min(64, H / Math.max(p.n, 1)), h = step * p.n;
    const y0 = a.y0 + head + (H - h) / 2, mid = (a.x0 + a.x1) / 2, half = phone() ? Math.min(92, a.x1 * .24) : Math.min(230, (a.x1 - a.x0) * .25);
    slots = { step, r: clamp(step * .4, 5.5, 15), xr: mid - half, xc: mid + half, y0, h, wide: !phone() };
    for (const n of nodes) { n.sx = n.kind === 'rider' ? slots.xr : slots.xc; n.sy = y0 + h * (n.kind === 'rider' ? p.rider : p.car).get(n.id); }
    headR.setAttribute('x', slots.xr); headC.setAttribute('x', slots.xc);
    for (const t of [headR, headC]) t.setAttribute('y', y0 - 18);
    empty.setAttribute('cx', slots.xc); emptyT.setAttribute('x', slots.xc + slots.r + 12);
    const me = nodes.find(n => n.me); empty.setAttribute('cy', me.sy); emptyT.setAttribute('y', me.sy + 4.5); empty.setAttribute('r', slots.r);
    const box = { l: Math.max(0, slots.xr - 190), r: Math.min(a.x1, slots.xc + 150) };
    hit.style.cssText = `left:${box.l}px;width:${box.r - box.l}px;top:${y0 - 6}px;height:${h + 12}px`;
    dirty = true;
  }

  /* ---------- marks ---------- */
  let scrim, headR, headC, empty, emptyT, dirty = true, viewKey = '';
  const shape = (app, r) => app ? `M0 ${-r * 1.2}L${r * 1.2} 0L0 ${r * 1.2}L${-r * 1.2} 0Z` : `M0 ${-r}A${r} ${r} 0 1 1 -.01 ${-r}Z`;
  function mark(n) {
    n.g = el('g', { class: `rd-node ${n.kind} ${n.cls}${n.me ? ' me' : ''}` }, gNodes);
    if (n.me) n.halo = el('path', { class: 'halo' }, n.g);
    n.shape = el('path', { class: 'shape', pathLength: 100 }, n.g);
    n.letter = el('text', { class: 'letter' }, n.g); n.letter.textContent = n.app ? 'L' : 'U';
    n.label = el('text', { class: 'label' }, gText);
    n.r = 0; n.s = 0; n.v = 0; n.o = 0;
  }
  function build(g) {
    clearMarks();
    const base = cur.world, own = new Set(g.l.filter(l => l[0] === cur.id).map(l => l[1])), got = new Map(g.m), used = new Map(g.m.map(m => [m[1], m[0]]));
    const N = new Set(g.N);
    for (const r of g.r) {
      const away = !got.has(r) && base.logCar[r] !== NONE && base.logT[r] === g.t;   // matched to a car outside the sample
      nodes.push({ kind: 'rider', id: r, app: core.riderApp[r], me: r === cur.id, own: r === cur.id, cls: got.has(r) || away ? 'got' : 'miss', away, xy: LAB.world.riderXY(r) });
    }
    for (const c of g.c) {
      const p = LAB.world.car(base, c, g.t), usable = N.has(c) || used.has(c) || g.l.some(l => l[1] === c && l[3]);
      nodes.push({ kind: 'car', id: c, app: core.carApp[c], own: own.has(c), cls: usable ? 'open' : 'blocked', xy: [p.x, p.y] });
    }
    const at = new Map(nodes.map(n => [n.kind + n.id, n]));
    for (const [r, c, eta, ok] of g.l) {
      const pts = routeTo(base, c, g.t, r), L = { a: at.get('car' + c), b: at.get('rider' + r), eta, ok, own: r === cur.id, pair: got.get(r) === c, pts, k: resample(pts, r === cur.id ? 72 : 24) };
      L.p = el('path', { class: `rd-link ${L.pair ? 'pair' : ok ? 'open' : 'blocked'}${L.own ? ' own' : ''}` }); links.push(L);
    }
    for (const L of [...links].sort((a, b) => a.pair - b.pair || a.own - b.own)) gLinks.append(L.p);
    for (const n of [...nodes].sort((a, b) => (a.me || 0) - (b.me || 0))) mark(n);
    const nR = g.r.length, nC = g.c.length;
    headR.textContent = plural(nR, 'rider'); headC.textContent = plural(nC, 'car');
    cur.plan = order(g); cur.lonely = g.m.length > 0 || !nC;
    emptyT.textContent = nC ? 'No car left' : 'No car in reach';
    describe();
  }
  function clearMarks() {
    nodes = []; links = []; extra = null; focusNode = null;
    for (const g of [gGhost, gLinks, gNodes, gText]) g.replaceChildren();
    headR = el('text', { class: 'rd-head' }, gText); headC = el('text', { class: 'rd-head' }, gText);
    empty = el('circle', { class: 'rd-empty' }, gGhost); emptyT = el('text', { class: 'rd-emptyt' }, gText);
  }
  // Labels: seconds to the assigned rider, or to whatever is selected.
  function describe() {
    const f = focusNode;
    for (const n of nodes) {
      const near = f ? links.filter(l => (l.a === f && l.b === n) || (l.b === f && l.a === n))[0] : null;
      const pair = links.find(l => l.pair && l.a === n), mine = links.find(l => l.own && l.a === n);
      n.lit = !f || n === f || !!near;
      n.tag = n === f ? (n.kind === 'rider' ? (n.me ? 'This rider' : 'Selected') : 'Selected')
        : near ? `${near.eta} s${near.ok ? '' : ', other app'}`
        : f ? '' : n.kind === 'car' ? (pair ? `${pair.eta} s` : mine ? `${mine.eta} s${mine.ok ? '' : ', other app'}` : n.cls === 'blocked' ? 'Other app' : 'Not shown')
        : n.me ? 'This rider' : zoneName(core.riderZone[n.id]) + (n.away ? ', car not shown' : '');
      n.street = n.kind === 'car' && mine ? `${mine.eta} s${mine.ok ? '' : ', other app'}` : n.me ? 'This rider' : '';
      n.g.classList.toggle('off', !n.lit); n.g.classList.toggle('sel', n === f);
    }
    for (const l of links) { l.p.classList.toggle('off', !!f && l.a !== f && l.b !== f); l.p.classList.toggle('sel', !!f && (l.a === f || l.b === f)); }
    dirty = true;
  }
  function choose(n) {
    focusNode = n; describe();
    const out = panel.querySelector('.rd-read'); if (!out) return;
    if (!n) { out.textContent = hintText(); return; }
    const l = links.filter(k => k.a === n || k.b === n).sort((a, b) => a.eta - b.eta), ok = l.filter(k => k.ok), no = l.length - ok.length, pair = l.find(k => k.pair);
    let s;
    if (n.kind === 'rider') {
      s = `${n.me ? 'This rider' : 'A rider in ' + zoneName(core.riderZone[n.id])} on ${appName(n.app)} could reach ${plural(ok.length, 'car')}.`;
      if (pair) s += ` The match sent one ${pair.eta} seconds away.`;
      else if (n.away) s += ' They got a car that is not in this picture.';
      else if (ok.length) s += ' All went to someone else.';
      if (no) s += ` ${no === 1 ? 'One more was' : no + ' more were'} on the other app.`;
    } else {
      const only = l.length && !ok.length;
      s = only ? `This ${appName(n.app)} car was close enough to ${plural(l.length, 'rider')} here, but on the other app.` : `This ${appName(n.app)} car could reach ${plural(ok.length, 'rider')} here.`;
      if (pair) s += ` It went to ${ok.length === 1 ? 'them' : 'one'}, ${pair.eta} seconds away.`; else if (!only) s += ' It went to someone outside this picture.';
    }
    out.textContent = s; live.textContent = s;
  }
  const hintText = () => nodes.length > 1 ? 'Tap a rider or a car to see its options.' : 'There is no car to draw a line to.';

  /* ---------- frame loop ---------- */
  function step(now) {
    raf = requestAnimationFrame(step);
    const dt = Math.min(.05, (now - last) / 1000 || .016); last = now;
    if (timeTween) {
      const u = clamp((now - timeTween.t0) / timeTween.ms), e = 1 - Math.pow(1 - u, 3);
      S.set({ t: u === 1 ? timeTween.to : lerp(timeTween.from, timeTween.to, e) });
      if (u === 1) { const d = timeTween.done; timeTween = null; d && d(); }
    }
    if (stopAt !== null && st.t >= stopAt) { const at = stopAt; stopAt = null; S.set({ playing: false, t: at }); render(); }
    const reduced = LAB.reduced();
    for (const n of nodes) {
      const to = goal && now >= n.go ? 1 : !goal && now >= n.go ? 0 : n.to; n.to = to;
      if (reduced) { if (n.s !== to) { n.s = to; n.v = 0; dirty = true; } }
      else if (n.s !== to || n.v) {
        for (let k = 0, h = dt / 4; k < 4; k++) { n.v += (92 * (to - n.s) - 15.4 * n.v) * h; n.s += n.v * h; }
        if (Math.abs(to - n.s) < .0006 && Math.abs(n.v) < .004) { n.s = to; n.v = 0; }
        dirty = true;
      }
    }
    grow(now);
    if (reveal) revealStep(now);
    if (!drawn) draw(); drawn = false;
  }
  const lifted = () => nodes.reduce((m, n) => Math.max(m, n.s), 0);
  let lastPaths = '';
  function grow(now) {                    // on-street lines, drawn by the map below the marks
    if (!cur) return;
    const up = lifted(), show = up < .015, e = u => 1 - Math.pow(1 - clamp(u), 3), rd = LAB.reduced();
    const list = [];
    if (level === 'street' || level === 'match' || level === 'rules' || level === 'served') {
      const mine = level === 'rules' ? [] : links.filter(l => l.own);
      mine.forEach((l, i) => list.push({ pts: l.flat ||= flat(l.pts), color: 'ink', width: 4, dash: !l.ok, alpha: show ? l.ok ? 1 : .6 : 0, grow: rd ? 1 : e((now - growAt - i * 90) / 900) }));
      if (cur.near && level === 'street') list.push({ pts: cur.near.flat ||= flat(cur.near.pts), color: 'ink', width: 3, dash: true, alpha: .8, grow: rd ? 1 : e((now - growAt) / 1400) });
      if (fateRoute) list.push({ pts: fateRoute, color: 'ride', width: 5, dash: false, alpha: 1, grow: rd ? 1 : e((now - growAt) / 1100) });
    }
    const key = list.map(p => p.alpha + ':' + p.grow.toFixed(3) + p.color + p.pts.length).join('|');
    if (key !== lastPaths) { lastPaths = key; LAB.map.paths(list); }
  }
  function draw() {
    if (!cur) return;
    const v = LAB.map.view(), key = [v.x, v.y, v.dist, v.pitch, v.bearing, innerWidth, innerHeight, extra ? st.t : 0].join();
    if (!dirty && key === viewKey) return;
    dirty = false; viewKey = key;
    const up = lifted(), P = (x, y) => LAB.map.project(x, y), ease = u => u * u * (3 - 2 * u);
    const all = extra ? [...nodes, extra] : nodes, edge = safe().x1, f = level === 'rules' ? cur.fates[rule] : level === 'served' ? cur.fate : null;
    for (const n of all) {
      const xy = n.at ? n.at() : n.xy, m = P(xy[0], xy[1]), s = n.s, arc = Math.sin(Math.PI * clamp(s));
      n.x = lerp(m.x, n.sx ?? m.x, s); n.y = lerp(m.y, n.sy ?? m.y, s) - arc * 26;
      if (n.me && level !== 'served') { const got = !!f && st.t >= f.at + f.eta; if (got !== !!n.got) { n.got = got; n.g.classList.toggle('got', got); n.g.classList.toggle('miss', !got); } }
      const street = n.me ? 13 : 10, big = slots ? slots.r * (n.me ? 1.22 : 1) : street, r = Math.max(2, lerp(street, big, clamp(s)) * (1 + .28 * arc));
      const see = n.own || n === extra ? 1 : ease(clamp(s * 2.2));
      const o = n === extra ? 1 : (level === 'city' && !n.me ? 0 : level === 'rules' && !n.me ? Math.min(see, ease(clamp(s * 2.2))) : see) * (Math.abs(m.x) < 6000 && Math.abs(m.y) < 6000 || s > .05 ? 1 : 0);
      if (Math.abs(r - n.r) > .05) { n.shape.setAttribute('d', shape(n.app, r)); n.halo && n.halo.setAttribute('d', shape(n.app, r + 5.5)); n.letter.setAttribute('font-size', Math.max(9, r * 1.05).toFixed(1)); n.letter.setAttribute('y', (Math.max(9, r * 1.05) * .355).toFixed(1)); n.letter.style.display = r < 7 ? 'none' : ''; n.r = r; }
      n.g.setAttribute('transform', `translate(${n.x.toFixed(1)} ${n.y.toFixed(1)})`); n.g.style.opacity = n.lit === false && s > .5 ? .28 : o;
      const inGraph = s > .55, tag = inGraph ? n.tag : n.street, roomy = !slots || slots.wide || n.kind === 'car' || n.me || focusNode;
      const fits = !inGraph || !slots || slots.step >= 14 || n.me || n === focusNode || (focusNode && n.lit);
      let text = roomy && fits ? tag || '' : ''; if (inGraph && slots && !slots.wide) text = text.replace(', other app', '');
      if (n.text !== text) { n.label.textContent = text; n.text = text; }
      const side = inGraph ? (n.kind === 'rider' ? -1 : 1) : n.x + r + 24 + text.length * 7 > edge ? -1 : 1, clash = Math.abs(s - .55) < .4 ? Math.abs(s - .55) / .4 : 1;
      n.label.setAttribute('text-anchor', side < 0 ? 'end' : 'start');
      n.label.setAttribute('x', (n.x + side * (r + 11 + (n.me ? 5 : 0))).toFixed(1)); n.label.setAttribute('y', (n.y + 4.5).toFixed(1));
      n.label.classList.toggle('strong', !!n.me || n === focusNode); n.label.style.opacity = o * (s === 0 || s === 1 ? 1 : clash) * (n.lit === false ? 0 : 1);
    }
    // On the street, a label that would cover another waits for the graph.
    const boxes = [];
    for (const n of [...all].sort((a, b) => (b.me || 0) - (a.me || 0))) if (n.s < .1 && n.text && +n.label.style.opacity) {
      const w = n.text.length * 6.8, x = +n.label.getAttribute('x'), x0 = n.label.getAttribute('text-anchor') === 'end' ? x - w : x;
      if (boxes.some(b => x0 < b[0] + b[2] && b[0] < x0 + w && Math.abs(n.y - b[1]) < 17)) n.label.style.opacity = 0; else boxes.push([x0, n.y, w]);
    }
    // Links keep the shape of the street route and straighten as their two ends leave the ground.
    const showing = up >= .015;
    gLinks.style.opacity = showing && level !== 'city' ? 1 : 0;
    if (showing) for (const l of links) {
      const u = ease(clamp(Math.min(l.a.s, l.b.s) * 1.08)), A = l.a, B = l.b; let d;
      if (u > .998) d = `M${A.x.toFixed(1)} ${A.y.toFixed(1)}L${B.x.toFixed(1)} ${B.y.toFixed(1)}`;
      else {
        d = ''; const k = l.k.length - 1, m = l.k.map(p => P(p[0], p[1])), ax = A.x - m[0].x, ay = A.y - m[0].y, bx = B.x - m[k].x, by = B.y - m[k].y;
        for (let i = 0; i <= k; i++) { const f = i / k, q = Math.abs(m[i].x) < 6000 && Math.abs(m[i].y) < 6000 ? u : 1; d += `${i ? 'L' : 'M'}${lerp(m[i].x + lerp(ax, bx, f), lerp(A.x, B.x, f), q).toFixed(1)} ${lerp(m[i].y + lerp(ay, by, f), lerp(A.y, B.y, f), q).toFixed(1)}`; }
      }
      l.p.setAttribute('d', d); l.p.style.setProperty('--in', l.own ? 1 : ease(clamp(u * 1.6)));
    }
    const h = level === 'match' ? ease(clamp((up - .6) / .4)) : 0;
    for (const e of [headR, headC]) e.style.opacity = h; scrim.style.opacity = level === 'city' ? 0 : ease(clamp(up)) * .5;
    for (const e of [empty, emptyT]) e.style.opacity = cur.lonely && !focusNode ? h : 0;
  }
  function lift(on) {
    goal = on ? 1 : 0; const now = performance.now();
    if (LAB.reduced()) { svg.classList.remove('rd-fade'); void svg.getBoundingClientRect(); svg.classList.add('rd-fade'); }
    if (on) place();
    const mid = nodes.find(n => n.me);
    for (const n of nodes) { n.to ??= 0; n.go = now + (on ? (n.own ? 0 : 130) : 0) + (mid && slots ? Math.min(220, Math.abs(n.sy - mid.sy) * .45) : 0); }
    hit.hidden = !on;
  }

  /* ---------- camera ---------- */
  function insets() {
    const r = panel.getBoundingClientRect();
    if (LAB.shell?.insets) return LAB.shell.insets();
    LAB.map.setInsets(panel.hidden ? { left: 0, right: 0, top: 0, bottom: 0 } : phone() ? { left: 0, right: 0, top: 56, bottom: innerHeight - r.top } : { left: 0, right: innerWidth - r.left, top: 56, bottom: 0 });
  }
  function frameOn(pts, min = 620, max = 6500) {
    // Measured in the turned view: across, and away from the reader, which the tilt foreshortens.
    const bearing = saved ? saved.view.bearing * .5 : 0, pitch = 30, a = bearing * Math.PI / 180, c = Math.cos(a), n = Math.sin(a);
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (const [x, y] of pts) { const u = x * c - y * n, v = x * n + y * c; x0 = Math.min(x0, u); x1 = Math.max(x1, u); y0 = Math.min(y0, v); y1 = Math.max(y1, v); }
    const q = safe(), v = LAB.map.view(), o = LAB.map.project(v.x, v.y), e = LAB.map.project(v.x + 10 * Math.cos(v.bearing * Math.PI / 180), v.y - 10 * Math.sin(v.bearing * Math.PI / 180));
    const f = Math.hypot(e.x - o.x, e.y - o.y) / 10 * v.dist, w = Math.max(140, q.x1 - q.x0 - (phone() ? 110 : 260)), h = Math.max(140, q.y1 - q.y0 - (phone() ? 70 : 130));
    const u = (x0 + x1) / 2, t = (y0 + y1) / 2;
    return { x: u * c + t * n, y: -u * n + t * c, dist: clamp(Math.max((x1 - x0) / w, (y1 - y0) * .87 / h) * f * 1.06, min, max), pitch, bearing };
  }

  /* ---------- panel ---------- */
  const icon = d => `<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="${d}" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
  const key = (cls, app = 0) => `<svg class="rd-key" viewBox="-12 -12 24 24" width="20" height="20" aria-hidden="true"><g class="rd-node ${cls}"><path class="shape" pathLength="100" d="${shape(app, 8.5)}"/></g></svg>`;
  function why() {
    const g = cur.g;
    if (g.first === 'h') return `${plural(g.fs, 'rider')} could reach only ${plural(g.fn, 'car')}.`;
    if (g.first === 'r') return g.rm === 1 ? 'One car was close enough. It was on the other app.' : `${g.rm} cars were close enough. ${g.rm === 2 ? 'Both' : 'All'} were on the other app.`;
    return 'No free car could get here in time.';
  }
  function more() {
    const g = cur.g, own = links.filter(l => l.own && l.ok);
    if (g.first === 'd') return `The limit is an 8 minute pickup.${cur.near ? ` The closest free car on either app was ${(length(cur.near.pts) / MILE).toFixed(1)} miles away by road.` : ''}`;
    if (g.first === 'r') return `This rider asked on ${appName(core.riderApp[cur.id])}. A car takes requests from one app only.`;
    if (g.fs === 2 && own.length === 1) { const o = links.find(l => l.pair); if (o) return `The car took the rider ${o.eta} seconds away. This one was ${own[0].eta} seconds away.`; }
    return `This rider was in range of ${own.length === 1 ? 'one of them' : own.length + ' of them'}. Someone in the group had to go without in this round.`;
  }
  function sample() {
    const g = cur.g;
    if (g.first === 'd') return 'Nobody to pair with in this round.';
    if (g.first === 'r') return 'Dashed lines are cars the app rule kept away.';
    const away = nodes.filter(n => n.away).length;
    return (g.fs > g.S.length || g.fn > g.N.length ? `The picture shows ${g.S.length} riders and ${g.N.length} cars from a group of ${g.fs} and ${g.fn}. ` : '') + (away ? `${away === 1 ? 'One rider here is' : away + ' riders here are'} served by a car outside it. ` : '') + 'Solid lines are the match. Thin lines are other options.';
  }
  function stripHTML() {
    const c = { h: 0, r: 0, d: 0 }; for (const k of cur.g.why) c[k]++;
    return `<div class="rd-wait"><h3>The ten-minute wait</h3>
      <div class="rd-strip" role="slider" tabindex="0" aria-label="Matching rounds" aria-valuemin="1" aria-valuemax="60" aria-valuenow="1">${[...cur.g.why].map(k => `<i class="${k}"></i>`).join('')}</div>
      <p class="rd-legend">${['h', 'r', 'd'].filter(k => c[k]).map(k => `<span><i class="${k}"></i>${REASON[k]} <b class="num">${c[k]}</b></span>`).join('')}</p>
      <p class="rd-round num"></p><p class="rd-note">Late rounds mostly read “too far”, because a car would have to arrive before ten minutes are up.</p></div>`;
  }
  function round(k) {
    const g = cur.g, box = panel.querySelector('.rd-strip'); if (!box) return;
    k = clamp(k, 0, g.why.length - 1); cur.round = k;
    [...box.children].forEach((e, i) => e.classList.toggle('on', i === k));
    const t = g.t + k * 10, w = g.why[k], n = g.n[k];
    const s = `${LAB.clock(t, true)}, round ${k + 1} of 60. ` + (w === 'h' ? n === 1 ? '1 car in range, needed by someone else.' : `${plural(n, 'car')} in range, all needed by others.` : w === 'r' ? 'Cars in range, but only on the other app.' : 'No car could arrive in time.');
    panel.querySelector('.rd-round').textContent = s; box.setAttribute('aria-valuenow', k + 1); box.setAttribute('aria-valuetext', s);
  }
  function header() {
    const b = (d, n, p) => `<button class="btn icon" data-do="${d}" aria-label="${n}" title="${n}">${icon(p)}</button>`;
    return `<header><h2 tabindex="-1">${level === 'city' ? 'Everyone it changed' : cur.g ? 'A missed rider' : 'A rider'}</h2>${level === 'city' ? '' : b('prev', 'Previous missed rider', 'M6 15l6-6 6 6') + b('next', 'Next missed rider', 'M6 9l6 6 6-6')}${b('close', 'Close', 'M6 6l12 12M18 6L6 18')}</header>`;
  }
  const trip = () => `<p class="rd-trip">${zoneName(core.riderZone[cur.id])} to ${core.destZone[cur.id] < 0 ? 'outside Manhattan' : zoneName(core.destZone[cur.id])}. Asked at <span class="num">${LAB.clock(core.riderT[cur.id], true)}</span> on ${appName(core.riderApp[cur.id])}.</p>`;
  function render(focus) {
    if (!cur) return;
    let h = header();
    if (level === 'street') h += trip() + `<p class="rd-why">${why()}</p><p class="muted rd-more">${more()}</p><button class="btn primary" data-do="match">See the match</button>
      <div class="rd-try"><h3>Others to visit</h3><div>${EXAMPLES.filter(e => e[0] !== cur.id && graphs[e[0]]).map(e => `<button data-id="${e[0]}">${e[1]}</button>`).join('')}</div></div>`;
    if (level === 'match') h += `<p class="rd-why">${why()}</p><p class="muted rd-more">${sample()}</p><p class="rd-read">${hintText()}</p><button class="btn primary" data-do="rules">What if the rule were different?</button>${stripHTML()}`;
    if (level === 'rules') {
      const f = rule && cur.fates[rule], w = rule && RULES.find(r => r[0] === rule);
      h += `<p class="rd-why">${!rule ? 'What if the rule were different?' : f === undefined ? 'Loading' : f ? `Picked up after ${LAB.fmt(f.wait)} seconds.` : 'Still no ride.'}</p>
      <p class="muted rd-more">${!rule || f === undefined ? 'Same riders, same requests, one rule changed at 17:00.' : f ? `If ${w[2]}, a car would be sent after ${secs(f.at - core.riderT[cur.id])} and arrive ${secs(f.eta)} later.` : `Even if ${w[2]}, the cars went to other people. A new rule reserves a car for nobody.`}</p>
      <div class="rd-rules" role="radiogroup" aria-label="Rule">${RULES.map(([k, n]) => { const q = cur.fates[k]; return `<button role="radio" data-rule="${k}" aria-checked="${k === rule}" tabindex="${k === (rule || 'pooled') ? 0 : -1}"><span>${n}</span>${q === undefined ? '' : q ? `<em class="num">${LAB.fmt(q.wait)} s</em>${key('rider got')}` : `<em>Missed</em>${key('rider miss')}`}</button>`; }).join('')}</div>
      <div class="rd-row">${f ? `<button class="btn" data-do="play">${st.playing ? 'Pause' : st.t >= f.at + f.eta ? 'Play again' : 'Play the pickup'}</button>` : ''}${rule ? '<button class="btn primary" data-do="city">See everyone it changed</button>' : ''}</div>
      <p class="rd-note">Each rule starts before this request, so the cars are already in slightly different places.</p>`;
    }
    if (level === 'city') {
      const d = cur.diff, net = d.gained.length - d.lost.length, f = cur.fates[rule];
      h += `<p class="muted rd-more">${RULES.find(r => r[0] === rule)[1]}, from 17:00 to 19:00.</p>
      <dl class="rd-count"><div>${key('rider got')}<dd class="num" data-n="gained">0</dd><dt>got a ride they had missed</dt></div><div>${key('rider miss')}<dd class="num" data-n="lost">0</dd><dt>lost a ride they had</dt></div></dl>
      <p class="rd-why">${net === 0 ? 'The city came out even.' : `That is ${plural(Math.abs(net), net > 0 ? 'more ride' : 'fewer ride').replace(/fewer rides?/, Math.abs(net) === 1 ? 'fewer ride' : 'fewer rides')} for the city.`}</p>
      <p class="muted rd-more">Out of ${LAB.fmt(cur.scored)} requests on this one evening. This rider ${f ? 'is one of those who gained' : 'missed out both times'}. Tap anyone on the map.</p>
      <button class="btn" data-do="up">Back to this rider</button>`;
    }
    if (level === 'served') h += servedHTML();
    body.innerHTML = h; panel.dataset.level = level; body.scrollTop = 0;
    if (level === 'match') round(cur.round || 0);
    if (focus) panel.querySelector('h2').focus({ preventScroll: true });
    insets(); if (slots || level === 'match') place();
  }
  function servedHTML() {
    const f = cur.fate, q = core.riderT[cur.id], alt = cur.alt;
    const line = f ? `<p class="rd-why">Picked up after ${LAB.fmt(f.wait)} seconds.</p><ol class="rd-steps"><li><b class="num">${LAB.clock(q, true)}</b> asked for a ride</li><li><b class="num">${LAB.clock(f.at, true)}</b> car sent</li><li><b class="num">${LAB.clock(f.at + f.eta, true)}</b> picked up</li></ol>` : '<p class="rd-why">No car came in ten minutes.</p>';
    return trip() + line + (alt ? `<p class="muted rd-more">${alt}</p>` : '') + (f ? `<div class="rd-row"><button class="btn primary" data-do="playserved">${st.playing ? 'Pause' : st.t >= f.at + f.eta ? 'Play again' : 'Play the pickup'}</button></div>` : '') +
      `<p class="rd-note">The arrows go to the nearest missed rider.</p>`;
  }

  /* ---------- levels ---------- */
  function base(patch) { self = true; S.set(patch); self = false; }
  function tween(to, done) {
    if (LAB.reduced() || Math.abs(st.t - to) < 1) { base({ t: to }); done && done(); return; }
    timeTween = { from: st.t, to, t0: performance.now(), ms: 1000, done };
  }
  function go(next, focus) {
    if (!cur) return;
    const was = level; level = next; const g = cur.g; stopAt = null;
    if (st.playing) base({ playing: false });
    if (reveal || was === 'city') { reveal = null; LAB.map.outcomes(null); }
    if (next !== 'rules') { fateRoute = null; dropExtra(); }
    if (next === 'street' && cur.near) {
      const n = cur.near; extra = { kind: 'car', id: n.c, app: core.carApp[n.c], cls: 'open', street: 'Closest free car', at: () => n.pts[0] }; mark(extra);
    }
    if (next === 'street' || next === 'match') { rule = null; base({ world: 'split', t: g.t }); }
    if (next !== 'match') focusNode = null;
    render(focus);
    const own = links.filter(l => l.own);
    if (next === 'street') {
      const pts = [LAB.world.riderXY(cur.id), ...own.flatMap(l => l.pts), ...(cur.near ? cur.near.pts : [])];
      LAB.map.dim(.62); LAB.map.focus({ riders: [cur.id], cars: own.map(l => l.a.id) }); lift(false);
      LAB.map.flyTo(frameOn(pts), { ms: was ? 700 : 1500 }); if (!was) growAt = performance.now() + 700;
      say(why());
    }
    if (next === 'match') { LAB.world.get('pooled'); LAB.map.dim(1); LAB.map.focus(null); describe(); lift(true); say(why() + ' ' + sample()); }
    if (next === 'rules') {
      lift(false); LAB.map.dim(.7); LAB.map.focus({ riders: [cur.id], cars: [] });
      const id = cur.id, all = async () => { for (const [k] of RULES) { const w = await LAB.world.get(k); if (cur?.id !== id) return; if (!(k in cur.fates)) { cur.fates[k] = fate(w, id); if (level === 'rules') render(); } } };
      pick(rule || 'pooled', focus).then(all);
    }
    if (next === 'city') {
      lift(false); LAB.map.dim(.35); LAB.map.focus({ riders: [cur.id], cars: [] }); LAB.map.home(1500);
      reveal = { t0: performance.now() + (LAB.reduced() ? 0 : 900), ms: LAB.reduced() ? 1 : 4200, u: -1 };
      say(`${cur.diff.gained.length} gained a ride and ${cur.diff.lost.length} lost one.`);
    }
    dirty = true;
  }
  function revealStep(now) {
    const u = clamp((now - reveal.t0) / reveal.ms); if (u === reveal.u || u === 0) return; reveal.u = u;
    const T = LAB.T_START + (LAB.T_END - LAB.T_START) * u, d = cur.diff, w = cur.other, end = i => w.logCar[i] === NONE ? core.riderT[i] + LIMIT : w.logT[i] + w.logEta[i], k = a => { let n = 0; for (const i of a) if (end(i) <= T) n++; return n; };
    LAB.map.outcomes({ gained: d.gained, lost: d.lost, upTo: u === 1 ? LAB.T_END + 600 : T });
    for (const q of ['gained', 'lost']) { const e = panel.querySelector(`[data-n=${q}]`); if (e) e.textContent = LAB.fmt(u === 1 ? d[q].length : k(d[q])); }
    if (u === 1) reveal = { ...reveal, t0: Infinity };
  }
  function dropExtra() { if (extra) { extra.g.remove(); extra.label.remove(); extra = null; dirty = true; } }
  async function pick(k, focus) {
    const my = ++token; rule = k; fateRoute = null; dropExtra(); stopAt = null; render();
    const w = await LAB.world.get(k); if (my !== token || !cur || level !== 'rules') return;
    const f = cur.fates[k] = fate(w, cur.id), xy = LAB.world.riderXY(cur.id);
    timeTween = null; base({ world: k, playing: false, t: f ? f.at : cur.g.t });
    if (f) {
      const pts = routeTo(w, f.car, f.at, cur.id); showCar(w, f, pts);
      LAB.map.focus({ riders: [cur.id], cars: [f.car] }); growAt = performance.now() + 200; LAB.map.flyTo(frameOn([xy, ...pts]), { ms: 900 });
    } else { LAB.map.focus({ riders: [cur.id], cars: [] }); LAB.map.flyTo({ x: xy[0], y: xy[1], dist: 1100, pitch: 30, bearing: saved.view.bearing * .5 }, { ms: 900 }); }
    render(focus); if (focus === 'rule') panel.querySelector(`[data-rule=${k}]`)?.focus();
    say(f ? `Picked up after ${f.wait} seconds.` : 'Still no ride.');
  }
  function showCar(w, f, pts) {
    dropExtra(); fateRoute = flat(pts);
    const apps = w.carApp[f.car];
    extra = { kind: 'car', id: f.car, app: apps, cls: 'open', street: '', at: () => { if (st.t <= f.at) return pts[0]; const p = LAB.world.car(w, f.car, st.t); return [p.x, p.y]; } };
    mark(extra); extra.s = 0;
  }
  function playPickup(f) {
    if (st.playing) { stopAt = null; base({ playing: false }); render(); return; }
    const end = f.at + f.eta, from = st.t >= end || st.t < f.at ? f.at : st.t;
    base({ t: from, speed: clamp(f.eta / 8, 6, 60), playing: true }); stopAt = end; render();
    panel.querySelector('[data-do=play],[data-do=playserved]')?.focus({ preventScroll: true });
  }
  async function city() {
    const my = ++token, k = rule, a = await LAB.world.get('split'), b = await LAB.world.get(k);
    if (my !== token || !cur) return; cur.diff = LAB.world.diff(a, b); cur.other = b; go('city', true);
  }
  function up() {
    if (!cur) return;
    if (focusNode) return choose(null);
    level === 'city' ? go('rules', true) : level === 'rules' ? go('match', true) : level === 'match' ? go('street', true) : close();
  }
  const say = s => { live.textContent = s; };

  /* ---------- open and close ---------- */
  async function open(id, from) {
    id = +id; if (cur?.id === id && level) return;
    const my = ++token, first = !saved;
    if (first) saved = { view: { ...LAB.map.view() }, t: st.t, playing: st.playing, speed: st.speed, world: st.world, compare: st.compare, scene: st.scene === 'rider' ? 'evening' : st.scene, drop: st.drop };
    const inWorld = from || saved.world;
    base({ playing: false, compare: null });
    graphs ||= (await LAB.data.load('graphs')).meta.graphs; missed ||= Object.keys(graphs).map(Number).sort((a, b) => a - b);
    const w = await LAB.world.get('split'), other = inWorld === 'split' ? null : await LAB.world.get(inWorld).catch(() => null);
    if (my !== token) return;
    if (!(id >= 0 && id < core.riderT.length)) { cur = null; close(); return; }
    clearMarks(); fateRoute = null; reveal = null; LAB.map.outcomes(null); timeTween = null; stopAt = null; rule = null; slots = null; goal = 0;
    const g = graphs[id];
    cur = { id, g, world: w, fates: {}, scored: core.scored.reduce((a, b) => a + b, 0), fate: fate(w, id) };
    base({ rider: id, scene: 'rider', world: 'split' });
    panel.hidden = false; svg.classList.add('rd-on'); if (!raf) { last = performance.now(); raf = requestAnimationFrame(step); }
    level = '';
    if (g) {
      build(g); if (g.first === 'd') cur.near = nearest(w, id, g.t - 1);
      tween(g.t); go('street', true);
      if (!first) growAt = performance.now() + 500;
    } else {
      const f = cur.fate; level = 'served';
      if (other) { const o = fate(other, id), k = RULES.find(r => r[0] === inWorld), n = k ? `If ${k[2]}` : 'With ten extra cars'; cur.alt = f && !o ? `That is the evening as it was. ${n}, this rider would be missed.` : f && o && o.wait !== f.wait ? `${n}, the wait would be ${o.wait} seconds.` : ''; }
      nodes = [{ kind: 'rider', id, app: core.riderApp[id], me: true, own: true, cls: f ? 'got' : 'miss', street: 'This rider', xy: LAB.world.riderXY(id) }]; mark(nodes[0]); lift(false);
      LAB.map.dim(.7); const at = f ? f.at : core.riderT[id]; tween(at, () => { if (cur?.id === id) render(); });
      const xy = LAB.world.riderXY(id); let pts = [xy];
      render(true);
      if (f) { pts = routeTo(w, f.car, f.at, id); showCar(w, f, pts); LAB.map.focus({ riders: [id], cars: [f.car] }); level = 'served'; }
      LAB.map.flyTo(frameOn([xy, ...pts]), { ms: 1500 }); growAt = performance.now() + 700;
      say(f ? `Picked up after ${f.wait} seconds.` : 'No car came.');
    }
  }
  function teardown() {
    token++; cancelAnimationFrame(raf); raf = 0; cur = null; level = ''; reveal = null; timeTween = null; stopAt = null; fateRoute = null; lastPaths = '';
    clearMarks(); panel.hidden = true; hit.hidden = true; svg.classList.remove('rd-on', 'rd-fade');
    LAB.map.paths([]); LAB.map.focus(null); LAB.map.outcomes(null); LAB.map.dim(0); insets();
  }
  function close() {
    const s = saved; if (!s) return;
    saved = null; teardown();
    base({ scene: st.scene === 'rider' ? s.scene : st.scene, rider: null, t: s.t, speed: s.speed, world: s.world, compare: s.compare });
    if (st.scene === s.scene) { LAB.map.flyTo(s.view, { ms: 900 }); base({ playing: s.playing }); }
    document.getElementById('map').focus({ preventScroll: true });
  }
  function hop(d) {
    let k = missed.findIndex(i => i >= cur.id); if (k < 0) k = missed.length;
    if (d > 0) k = missed[k] === cur.id ? k + 1 : k; else k--;
    open(missed[(k + missed.length) % missed.length]);
  }

  async function init() {
    core = LAB.world.core; svg = document.getElementById('overlay'); ui = document.getElementById('ui');
    const root = el('g', { class: 'rd-root' }, svg); scrim = el('rect', { class: 'rd-scrim', width: '100%', height: '100%' }, root); gGhost = el('g', {}, root); gLinks = el('g', {}, root); gNodes = el('g', {}, root); gText = el('g', {}, root);
    hit = $('<div class="rd-hit" tabindex="0" role="application" aria-label="Riders on the left, cars on the right. Use the arrow keys to move between them." hidden></div>');
    panel = $('<section class="glass rd-panel" aria-label="Rider" hidden><div class="rd-body"></div></section>'); body = panel.firstElementChild;
    live = $('<p class="sr" aria-live="polite"></p>'); ui.append(hit, panel, live); clearMarks();

    panel.addEventListener('click', e => {
      const b = e.target.closest('button'); if (!b) return;
      if (b.dataset.id) return open(+b.dataset.id);
      if (b.dataset.rule) return pick(b.dataset.rule, 'rule');
      ({ up, close, prev: () => hop(-1), next: () => hop(1), match: () => go('match', true), rules: () => { rule = null; go('rules', true); }, city, play: () => playPickup(cur.fates[rule]), playserved: () => playPickup(cur.fate) })[b.dataset.do]?.();
    });
    const stripAt = e => { const s = e.target.closest?.('.rd-strip'); if (!s) return; const r = s.getBoundingClientRect(); round(Math.floor((e.clientX - r.left) / r.width * 60)); };
    panel.addEventListener('pointermove', stripAt); panel.addEventListener('pointerdown', stripAt);
    panel.addEventListener('keydown', e => {
      const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (e.target.matches('.rd-strip') && (d || e.key === 'Home' || e.key === 'End')) { round(e.key === 'Home' ? 0 : e.key === 'End' ? 59 : (cur.round || 0) + d); e.preventDefault(); e.stopPropagation(); }
      else if (e.target.dataset?.rule && d) { const i = RULES.findIndex(r => r[0] === e.target.dataset.rule); pick(RULES[(i + d + 4) % 4][0], 'rule'); e.preventDefault(); e.stopPropagation(); }
    });
    hit.addEventListener('click', e => {
      let best = null, d = 34; for (const n of nodes) { const k = Math.hypot((n.x - e.clientX) * .35, n.y - e.clientY); if (k < d) { d = k; best = n; } }
      choose(best === focusNode ? null : best);
    });
    hit.addEventListener('keydown', e => {
      if (!/^Arrow/.test(e.key)) return; e.preventDefault(); e.stopPropagation();
      const f = focusNode || nodes.find(n => n.me); if (!focusNode) return choose(f);
      const side = /Left|Right/.test(e.key), list = nodes.filter(n => n.kind === (side ? (e.key === 'ArrowLeft' ? 'rider' : 'car') : f.kind)).sort((a, b) => a.sy - b.sy);
      if (side) { if (list.includes(f)) return; const mates = links.filter(l => l.a === f || l.b === f).sort((a, b) => b.pair - a.pair || a.eta - b.eta)[0]; choose(mates ? (mates.a === f ? mates.b : mates.a) : list[0]); }
      else choose(list[clamp(list.indexOf(f) + (e.key === 'ArrowDown' ? 1 : -1), 0, list.length - 1)]);
    });
    addEventListener('keydown', e => { if (e.key === 'Escape' && st.scene === 'rider' && cur) { e.preventDefault(); e.stopImmediatePropagation(); up(); } }, true);
    addEventListener('click', e => { if (cur && e.target.closest?.('.sh-back')) { e.preventDefault(); e.stopImmediatePropagation(); up(); } }, true);
    addEventListener('resize', () => { if (cur) { insets(); place(); dirty = true; } });
    LAB.map.onFrame(() => { if (cur) { dirty = true; draw(); drawn = true; } });
    LAB.map.onTap(h => {
      if (!h || h.kind !== 'rider' || st.scene === 'evidence') return;
      if (cur?.id === h.id) { if (level === 'street') go('match', true); return; }
      open(h.id, h.world || st.world);
    });
    S.on(['scene', 'rider'], () => {
      if (self) return;
      if (st.scene === 'rider' && st.rider !== null) { if (cur?.id !== st.rider) open(st.rider); }
      else if (st.scene !== 'rider' && saved) { const s = saved; saved = null; teardown(); base({ rider: null, t: s.t, speed: s.speed, world: s.world, compare: s.compare, playing: false }); if (st.scene === 'evening') LAB.map.flyTo(s.view, { ms: 900 }); }
      else if (st.scene === 'rider' && st.rider === null && saved) close();
    });
    S.on(['playing'], () => { if (!cur || self) return; if (level === 'rules' || level === 'served') render(); else if (st.playing) base({ playing: false }); });
    if (st.scene === 'rider' && st.rider !== null) open(st.rider);
  }
  LAB.rider = { init, open, close, up };
})();
