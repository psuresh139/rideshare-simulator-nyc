// Ten extra drivers: glowing streets, a token to drop on a zone, and what the city really gained.
(() => {
  const S = LAB.store, st = S.state, NONE = 65535, BASE = 11369, END = 10800;
  const $ = h => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild; };
  const rides = n => `${LAB.fmt(Math.abs(n))} ${Math.abs(n) === 1 ? 'ride' : 'rides'}`, trips = n => `${LAB.fmt(n)} ${n === 1 ? 'trip' : 'trips'}`;
  let core, gain, zonesEv, split, panel, live, on = false, zones = [], active = -1, open = false, hover = null;
  let run = null, prev = null, token = 0, glow = null, oldSpeed = null, drag = null, self = false, shown = '';

  const set = p => { self = true; S.set(p); self = false; };
  const say = s => { live.textContent = s; };
  const name = z => LAB.world.zones[z].name;

  /* ---------- glowing streets ---------- */
  function snapshot() { const T = gain.meta.times; let k = 0; while (k < T.length - 1 && T[k + 1] <= st.t) k++; return k; }
  function light(now) {
    const k = snapshot(), n = gain.zone.length, alpha = run ? 0 : 1;
    if (!glow) glow = { k: -1, v: new Float32Array(n), from: new Float32Array(n), to: new Float32Array(n), t0: 0, alpha: 0, done: false };
    if (glow.k !== k) {
      glow.from.set(glow.v); const at = (k * 3 + 2) * n; for (let i = 0; i < n; i++) glow.to[i] = Math.pow(gain.p4000[at + i] / 12, 4);   // steeper than linear so frequent streets stand out; the legend uses the same curve
      glow.k = k; glow.t0 = now; glow.done = false;
      const e = panel.querySelector('.dv-when'); if (e) e.textContent = LAB.clock(gain.meta.times[k]);
    }
    if (glow.done && glow.alpha === alpha) return;
    const u = LAB.reduced() ? 1 : Math.min(1, (now - glow.t0) / 600);
    for (let i = 0; i < n; i++) glow.v[i] = glow.from[i] + (glow.to[i] - glow.from[i]) * u;
    glow.alpha = alpha; glow.done = u === 1;
    LAB.map.streets(alpha ? { values: glow.v, alpha } : null);
  }
  function loop(now) {
    if (!on) return; requestAnimationFrame(loop);
    if (gain) light(now);
    if (drag) carry(now);
  }

  /* ---------- counting ---------- */
  // Own trips and net rides both count people by when they asked, so the two bars share one denominator.
  function tally(w) {
    const n = (END - 3600) / 10 + 1, own = new Int32Array(n), net = new Int32Array(n);
    for (let i = 0; i < core.riderT.length; i++) if (core.scored[i]) {
      const k = Math.min(n - 1, Math.max(0, Math.ceil((core.riderT[i] - 3600) / 10))), a = split.logCar[i] !== NONE, b = w.logCar[i] !== NONE;
      if (b && w.logCar[i] >= BASE) own[k]++;
      net[k] += b - a;
    }
    let hi = 1, lo = 0; for (let k = 1; k < n; k++) { own[k] += own[k - 1]; net[k] += net[k - 1]; }
    for (let k = 0; k < n; k++) { hi = Math.max(hi, own[k], net[k]); lo = Math.min(lo, net[k]); }
    return { own, net, hi, lo };
  }
  function update() {
    if (!on || !run) return;
    const { tally: a, diff } = run, k = Math.max(0, Math.min(a.own.length - 1, Math.floor((st.t - 3600) / 10))), own = a.own[k], net = a.net[k], done = st.t >= END;
    const key = `${k}|${done}|${st.playing}`; if (key === shown) return; shown = key;
    LAB.map.outcomes({ gained: diff.gained, lost: diff.lost, upTo: st.t });
    const span = a.hi - a.lo, X = v => (v - a.lo) / span * 100, q = s => panel.querySelector(s);
    const bar = (s, v) => { const e = q(s); e.style.left = X(Math.min(0, v)) + '%'; e.style.width = Math.abs(v) / span * 100 + '%'; e.classList.toggle('down', v < 0); };
    bar('.dv-own', own); bar('.dv-net', net); for (const e of panel.querySelectorAll('.dv-zero')) e.style.left = X(0) + '%';
    q('.dv-ownn').textContent = LAB.fmt(own); q('.dv-netn').textContent = LAB.signed(net);
    const rest = own - net, others = rest > 0 ? ` The other cars gave ${LAB.fmt(rest)} fewer.` : rest < 0 ? ` The other cars gave ${LAB.fmt(-rest)} more.` : '';
    q('.dv-say').textContent = done
      ? (net > 0 ? `The city gained ${rides(net)}.` : net < 0 ? `The city ended with ${rides(net)} fewer.` : 'The city gained no rides at all.') + others
      : `Counting people who asked by ${LAB.clock(st.t)}.`;
    q('.dv-say').classList.toggle('end', done);
    if (done && !run.told) { run.told = true; say(`The ten cars took ${trips(own)}. ${q('.dv-say').textContent}`); }
  }

  /* ---------- panel ---------- */
  function tray() {
    panel.className = 'glass dv-panel';
    panel.innerHTML = `<h2 tabindex="-1">Where would ten more drivers help?</h2>
      <div class="dv-tray"><button class="dv-token" aria-describedby="dv-how"><b class="num">10</b><span>drivers</span></button><p id="dv-how">Drag them onto the map, or pick a zone.</p></div>
      <div class="dv-find"><input type="text" role="combobox" aria-expanded="false" aria-controls="dv-list" aria-autocomplete="list" aria-label="Find a zone" placeholder="Find a zone" autocomplete="off" spellcheck="false"><ul id="dv-list" role="listbox" aria-label="Zones" hidden></ul></div>
      <div class="dv-legend"><p>Evenings out of 12 when one more car on that street meant one more match, at <b class="dv-when num">${LAB.clock(gain ? gain.meta.times[snapshot()] : 3600)}</b>.</p>
      <div class="dv-ramp" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div><p class="dv-ends num"><span>None</span><span>All 12</span></p></div>
      ${prevLine()}`;
    const i = panel.querySelector('input'); i.addEventListener('input', () => { open = true; active = 0; list(); }); i.addEventListener('focus', () => { open = true; active = -1; list(); });
    i.addEventListener('blur', () => setTimeout(() => { if (document.activeElement !== i) { open = false; list(); } }, 120));
    i.addEventListener('keydown', keys);
    const l = panel.querySelector('ul'); l.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') e.preventDefault(); });
    l.addEventListener('click', e => { const o = e.target.closest('[data-zone]'); if (o) drop(+o.dataset.zone); });
    l.addEventListener('pointermove', e => { const o = e.target.closest('[data-zone]'); if (o && e.pointerType === 'mouse') lightZone(+o.dataset.zone); });
    const t = panel.querySelector('.dv-token'); t.addEventListener('pointerdown', grab); t.addEventListener('click', e => { if (!e.detail) i.focus(); });
    LAB.shell?.insets?.();
  }
  const prevLine = () => prev ? `<p class="dv-prev">Before this, ${name(prev.zone)}: ${trips(prev.own)} for the ten cars, ${LAB.signed(prev.net)} for the city.</p>` : '';
  const matches = () => { const q = (panel.querySelector('input')?.value || '').trim().toLowerCase(); return zones.filter(z => name(z).toLowerCase().includes(q)); };
  function list() {
    const u = panel.querySelector('ul'), i = panel.querySelector('input'); if (!u) return;
    const m = matches(); active = Math.min(active, m.length - 1);
    u.hidden = !open; i.setAttribute('aria-expanded', open); panel.classList.toggle('finding', open);
    u.innerHTML = m.length ? m.map((z, k) => `<li role="option" id="dv-o${z}" data-zone="${z}" aria-selected="${k === active}">${name(z)}</li>`).join('') : '<li class="none">No zone by that name.</li>';
    if (open && m[active] !== undefined) { i.setAttribute('aria-activedescendant', 'dv-o' + m[active]); u.children[active].scrollIntoView({ block: 'nearest' }); lightZone(m[active]); }
    else { i.removeAttribute('aria-activedescendant'); if (!drag) lightZone(null); }
  }
  function keys(e) {
    const m = matches(), d = { ArrowDown: 1, ArrowUp: -1 }[e.key];
    if (d) { open = true; active = active < 0 ? (d > 0 ? 0 : m.length - 1) : (active + d + m.length) % m.length; list(); e.preventDefault(); }
    else if (e.key === 'Enter' && m.length) { e.preventDefault(); drop(m[Math.max(0, active)]); }
    else if (e.key === 'Escape' && open) { open = false; list(); e.preventDefault(); e.stopPropagation(); }
  }
  function lightZone(z) { if (hover === z) return; hover = z; LAB.map.zone(z ?? (run ? run.zone : null), { alpha: z && !LAB.world.zones[z].eligible ? .35 : 1 }); }

  function result(z) {
    const w = LAB.moves.at[7000].ten.areas[z], zero = w.lo <= 0 && w.hi >= 0, f = v => LAB.fmt(Math.abs(v), 0), g = v => (v < 0 ? '−' : '') + f(v);
    panel.className = 'glass dv-panel result';
    panel.innerHTML = `<h2 tabindex="-1">Ten drivers in ${name(z)}</h2>
      <p class="dv-sub">They start at 17:00, on this one evening.</p>
      <div class="dv-bars"><p>Trips the ten cars took <b class="dv-ownn num">0</b></p><div class="dv-bar"><i class="dv-own"></i><s class="dv-zero"></s></div>
      <p>Net rides for the city <b class="dv-netn num">0</b></p><div class="dv-bar"><i class="dv-net"></i><s class="dv-zero"></s></div></div>
      <p class="dv-key"><span><i class="k-gain"></i>Gained a ride</span><span><i class="k-miss"></i>Lost a ride</span></p>
      <p class="dv-say"></p>
      <p class="dv-mean">One evening can land far from the average, and this one has only 4,000 cars out. Over 118 evenings with 7,000, ten cars here make ${f(w.own, 0)} trips and add ${g(w.net, 0)} rides to the city (95% interval ${g(w.lo)} to ${g(w.hi)}).${zero ? ' That includes zero, so there may be no gain at all.' : ''}</p>
      ${prevLine()}<div class="dv-row"><button class="btn primary" data-do="back">Take them back</button><button class="btn" data-do="again">Play again</button></div>`;
    LAB.shell?.insets?.();
  }

  /* ---------- dropping ---------- */
  async function drop(z, fresh = true) {
    const my = ++token, same = run && run.zone === z; open = false;
    if (run && !same) keep();
    set({ playing: false, compare: null });
    const w = await LAB.world.get('plus10-' + z).catch(() => null); if (my !== token || !on) return;
    if (!w) { say('That zone could not be loaded.'); return; }
    if (prev && prev.zone === z) prev = null;
    run = { zone: z, tally: tally(w), diff: LAB.world.diff(split, w) }; shown = ''; hover = null;
    LAB.map.zone(z, { alpha: 1 }); LAB.map.dim(.35); result(z);
    oldSpeed ??= st.speed;
    set({ drop: z, world: w.name, ...(fresh ? { t: 3600, speed: 180, playing: true } : {}) });
    update(); say(`Ten drivers added in ${name(z)}.`); if (fresh) panel.querySelector('h2').focus({ preventScroll: true });
  }
  function keep() { const a = run.tally; prev = { zone: run.zone, own: a.own[a.own.length - 1], net: a.net[a.net.length - 1] }; }
  function takeBack() {
    if (!run) return; token++; keep(); run = null; hover = null; shown = '';
    LAB.map.outcomes(null); LAB.map.zone(null); LAB.map.dim(.45);
    set({ drop: null, world: 'split', playing: false, t: 3600, ...(oldSpeed ? { speed: oldSpeed } : {}) }); oldSpeed = null;
    tray(); panel.querySelector('h2').focus({ preventScroll: true });
  }

  /* ---------- the token ---------- */
  function grab(e) {
    if (e.button || drag) return; e.preventDefault();
    const src = e.currentTarget, r = src.getBoundingClientRect(), f = $('<div class="dv-float"><div class="dv-token"><b class="num">10</b><span>drivers</span></div><p hidden></p></div>');
    document.getElementById('ui').append(f); src.classList.add('gone'); src.setPointerCapture(e.pointerId);
    const x = r.left + r.width / 2, y = r.top + r.height / 2;
    drag = { f, src, id: e.pointerId, touch: e.pointerType !== 'mouse', x, y, vx: 0, vy: 0, s: 1, vs: 0, px: e.clientX, py: e.clientY, x0: x, y0: y, zone: null, last: performance.now(), goal: null, moved: false };
    const move = v => { if (v.pointerId !== drag?.id || drag.goal) return; drag.px = v.clientX; drag.py = v.clientY; if (Math.hypot(v.clientX - e.clientX, v.clientY - e.clientY) > 6) drag.moved = true; aim(); };
    const up = v => {
      if (v.pointerId !== drag?.id || drag.goal) return;
      for (const [n, h] of [['pointermove', move], ['pointerup', up], ['pointercancel', up]]) src.removeEventListener(n, h);
      const z = v.type === 'pointerup' && drag.moved && drag.ok ? drag.zone : null;
      if (z) { const c = LAB.world.zones[z].center, p = LAB.map.project(c[0], c[1]); drag.goal = { x: p.x, y: p.y, s: .3, z }; }
      else { drag.goal = { x: drag.x0, y: drag.y0, s: 1, z: null }; lightZone(null); if (!drag.moved) panel.querySelector('input')?.focus(); }
      f.querySelector('p').hidden = true;
    };
    for (const [n, h] of [['pointermove', move], ['pointerup', up], ['pointercancel', up]]) src.addEventListener(n, h);
  }
  const lift = () => drag.touch ? 58 : 0;          // keep the token clear of a finger
  function aim() {
    const over = document.elementFromPoint(drag.px, drag.py - lift()), clear = !over?.closest('.glass') || over.closest('.dv-float');
    const xy = clear ? LAB.map.unproject(drag.px, drag.py - lift()) : null, z = xy ? LAB.world.zoneAt(xy[0], xy[1]) : null, p = drag.f.querySelector('p');
    drag.zone = z; drag.ok = z !== null && LAB.world.zones[z].eligible; lightZone(z);
    p.hidden = z === null; if (z !== null) p.textContent = drag.ok ? name(z) : `${name(z)} was not tested`; p.classList.toggle('no', !drag.ok);
  }
  function carry(now) {
    const d = drag, dt = Math.min(.04, (now - d.last) / 1000); d.last = now;
    const g = d.goal || { x: d.px, y: d.py - lift(), s: 1.12 }, k = d.goal ? 210 : 520, c = 2 * .82 * Math.sqrt(k);
    if (LAB.reduced()) { d.x = g.x; d.y = g.y; d.s = g.s; d.vx = d.vy = 0; }
    else for (let i = 0, h = dt / 4; i < 4; i++) for (const [p, v, to] of [['x', 'vx', g.x], ['y', 'vy', g.y], ['s', 'vs', g.s]]) { d[v] += (k * (to - d[p]) - c * d[v]) * h; d[p] += d[v] * h; }
    d.f.style.transform = `translate(${d.x}px,${d.y}px)`; d.f.firstElementChild.style.transform = `translate(-50%,-50%) scale(${d.s}) rotate(${Math.max(-10, Math.min(10, d.vx * .008))}deg)`;
    if (d.goal && Math.hypot(d.x - g.x, d.y - g.y) < 2 && Math.hypot(d.vx, d.vy) < 40) { d.f.remove(); d.src.classList.remove('gone'); drag = null; if (g.z) drop(g.z); }
  }
  function letGo() { if (drag) { drag.f.remove(); drag.src.classList.remove('gone'); drag = null; } }

  /* ---------- scene ---------- */
  async function enter() {
    on = true; const my = ++token; panel.hidden = false; tray(); requestAnimationFrame(loop);
    LAB.map.dim(st.drop ? .35 : .45); LAB.map.home(1400);
    if (!gain) {
      const [g, e, s] = await Promise.all([LAB.data.load('gain'), LAB.data.load('evidence'), LAB.world.get('split')]);
      gain = g; zonesEv = e.meta.zones['4000']; split = s; if (my !== token || !on) return;
    }
    if (st.drop !== null) { if (LAB.world.zones[st.drop]?.eligible) drop(st.drop, false); else set({ drop: null }); }
    else say('Drag ten drivers onto the map, or type a zone name.');
  }
  function leave() {
    on = false; token++; letGo(); panel.hidden = true; glow = null; hover = null; shown = '';
    if (run) { keep(); run = null; }
    LAB.map.streets(null); LAB.map.zone(null); LAB.map.outcomes(null); LAB.map.dim(0);
    if (st.scene !== 'rider') set({ drop: null, playing: false, world: 'split', ...(oldSpeed ? { speed: oldSpeed } : {}) });
    oldSpeed = null;
  }
  async function init() {
    core = LAB.world.core;
    zones = Object.keys(LAB.world.zones).map(Number).filter(z => LAB.world.zones[z].eligible).sort((a, b) => name(a).localeCompare(name(b)));
    panel = $('<section class="glass dv-panel" aria-label="Ten more drivers" hidden></section>'); live = $('<p class="sr" aria-live="polite"></p>');
    document.getElementById('ui').append(panel, live);
    panel.addEventListener('click', e => { const d = e.target.closest('[data-do]')?.dataset.do; if (d === 'back') takeBack(); if (d === 'again') set({ t: 3600, speed: 180, playing: true }); });
    addEventListener('keydown', e => {
      if (e.key !== 'Escape' || st.scene !== 'drivers') return;
      if (drag) { drag.goal = { x: drag.x0, y: drag.y0, s: 1, z: null }; lightZone(null); }
      else if (run && !document.querySelector('dialog[open]')) takeBack(); else return;
      e.preventDefault(); e.stopImmediatePropagation();
    }, true);
    S.on(['t', 'playing'], update);
    S.on(['scene', 'drop'], (s, changed) => {
      if (st.scene === 'drivers' && !on) enter();
      else if (st.scene !== 'drivers' && on) leave();
      else if (on && !self && changed.includes('drop') && gain) st.drop === null ? takeBack() : run?.zone !== st.drop && drop(st.drop, false);
    });
    if (st.scene === 'drivers') enter();
  }
  LAB.drivers = { init };
})();
