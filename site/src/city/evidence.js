// The reading view: four figures from twelve simulated evenings. Every value is read from data/evidence.js.
(() => {
  const S = LAB.store, st = S.state, NS = 'http://www.w3.org/2000/svg';
  const f = LAB.fmt, pct = v => f(v, 1) + '%', mmss = s => Math.floor(Math.round(s) / 60) + ':' + String(Math.round(s) % 60).padStart(2, '0');
  const neg = (v, d) => (v < 0 && +v.toFixed(d) !== 0 ? '−' : '') + f(Math.abs(v), d), range = (a, b, d) => `${neg(a, d)} to ${neg(b, d)}`;
  const date = iso => new Date(iso + 'T12:00:00').toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'long' });
  const html = (s, cls) => { const d = document.createElement('div'); if (cls) d.className = cls; d.innerHTML = s; return d; };
  const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const lin = (a, b, p, q) => { const g = v => p + (v - a) / (b - a) * (q - p); g.inv = x => a + (x - p) / (q - p) * (b - a); return g; };
  const nearest = (list, by) => list.reduce((best, x, i) => { const d = by(x, i); return d < best[1] ? [i, d] : best; }, [0, Infinity])[0];
  let D, sheet, body, figs = [], loaded = null;

  const svg = (w, h, inner) => { const s = document.createElementNS(NS, 'svg'); s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.setAttribute('width', w); s.setAttribute('height', h); s.setAttribute('aria-hidden', 'true'); s.innerHTML = inner; return s; };
  const T = (x, y, s, a = 'start', c = '') => `<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${s}</text>`;
  const V = (x, a, b, c = '') => `<path class="${c}" d="M${x} ${a}V${b}"/>`, H = (y, a, b, c = '') => `<path class="${c}" d="M${a} ${y}H${b}"/>`;
  const dot = (x, y, r, c = '') => `<circle cx="${x}" cy="${y}" r="${r}" class="${c}"/>`;

  // One focusable surface per figure: drag, hover or arrow keys all call the same pick.
  function surface(el, { label, pick, key, hover, leave }) {
    el.tabIndex = 0; el.setAttribute('role', 'slider'); el.setAttribute('aria-label', label);
    let down = false;
    const at = e => { const b = el.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
    el.addEventListener('pointerdown', e => { if (e.button) return; down = true; el.setPointerCapture(e.pointerId); el.focus({ preventScroll: true }); pick(...at(e)); });
    el.addEventListener('pointermove', e => { if (down) pick(...at(e)); else if (hover && e.pointerType === 'mouse') hover(...at(e)); });
    for (const k of ['pointerup', 'pointercancel']) el.addEventListener(k, () => { down = false; });
    if (leave) el.addEventListener('pointerleave', () => { if (!down) leave(); });
    el.addEventListener('keydown', e => { if (e.altKey || e.metaKey || e.ctrlKey) return; if (key(e.key, e.shiftKey) !== false) e.preventDefault(); });
  }
  const stepper = (get, set, n) => k => {
    const i = get(), to = { ArrowRight: i + 1, ArrowUp: i + 1, ArrowLeft: i - 1, ArrowDown: i - 1, Home: 0, End: n() - 1 }[k];
    if (to === undefined) return false;
    set(Math.max(0, Math.min(n() - 1, to)));
  };
  const value = (el, i, n, text) => {
    if (text instanceof Element) text = [...text.children].map(c => c.textContent.trim().replace(/[.]$/, '')).join('. '); el.setAttribute('aria-valuemin', 1); el.setAttribute('aria-valuemax', n); el.setAttribute('aria-valuenow', i + 1); el.setAttribute('aria-valuetext', text); };

  function figure(title, lead, note) {
    const s = document.createElement('section');
    s.className = 'ev-fig';
    s.append(html(`<h3>${title}</h3><p class="ev-lead">${lead}</p>`), html('', 'ev-body'), html(`<p class="ev-note">${note}</p>`));
    const d = document.createElement('details');
    d.innerHTML = '<summary>Show table</summary><div class="ev-table" tabindex="0" role="region" aria-label="Table"></div>';
    d.ontoggle = () => { d.firstChild.textContent = d.open ? 'Hide table' : 'Show table'; if (d.open) fill(); };
    s.append(d); body.append(s);
    let make = null;
    const fill = () => { if (d.open && make) { const { head, rows } = make(); d.lastChild.innerHTML = `<table><thead><tr>${head.map(h => `<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((c, i) => i ? `<td>${c}</td>` : `<th scope="row">${c}</th>`).join('')}</tr>`).join('')}</tbody></table>`; } };
    return { el: s.querySelector('.ev-body'), table: fn => { make = fn; fill(); }, refresh: fill };
  }
  const seg = (label, options, get, set) => {
    const g = html(options.map(([v, t]) => `<button type="button" data-v="${v}">${t}</button>`).join(''), 'seg');
    g.setAttribute('role', 'group'); g.setAttribute('aria-label', label);
    const show = () => { for (const b of g.children) b.setAttribute('aria-pressed', b.dataset.v === String(get())); };
    g.onclick = e => { const b = e.target.closest('button'); if (b) { set(b.dataset.v); show(); } };
    show(); return g;
  };

  // 3. Eight starting fleets
  function fleets() {
    const F = D.fleet, fig = figure('Splitting costs rides at every fleet size we tried',
      'The records do not say how many cars were on the road, so we ran the same twelve evenings with eight starting fleets. Drag across them.',
      'Average wait counts a missed rider as ten minutes. Brackets are 95% intervals from resampling the twelve evenings.');
    let i = F.findIndex(x => x.fleet === 4000), day = null;
    const top = html('', 'ev-plot'), say = html('', 'ev-say'), pair = html('', 'ev-plot'), who = html('', 'ev-read');
    fig.el.append(top, say, pair, who);
    const days = F.map(x => { const m = new Map(); for (const [, iso, fl, arm, w, c] of D.daily) if (fl === x.fleet && arm < 2) { if (!m.has(iso)) m.set(iso, { iso, wait: [], done: [] }); m.get(iso).wait[arm] = w; m.get(iso).done[arm] = c; } return [...m.values()]; });
    const span = k => Math.max(...days.map(d => { const v = d.flatMap(x => x[k]); return Math.max(...v) - Math.min(...v); })) * 1.08;
    const spans = { wait: span('wait'), done: span('done') };
    let X, S2;
    function draw() {
      const w = fig.el.clientWidth, L = 6, R = 6, h = 296;
      X = lin(500, 7000, L + 12, w - R - 40);
      const plot = (y0, y1, max, ticks, name, m, lo, hi, c) => {
        const Y = lin(0, max, y1, y0);
        return T(0, y0 - 14, name, 'start', 'name') + ticks.map(v => H(Y(v), 0, w, v ? 'grid' : 'axis') + (v ? T(w, Y(v) - 4, v, 'end') : '')).join('') +
          F.map((x, k) => V(X(x.fleet), Y(lo(x)), Y(hi(x)), 'ci' + (k === i ? ' on' : '')) + dot(X(x.fleet), Y(m(x)), k === i ? 6 : 4.5, c + (k === i ? ' on' : ''))).join('');
      };
      top.replaceChildren(svg(w, h, V(X(F[i].fleet), 26, 270, 'cursor') +
        plot(30, 134, 24, [0, 10, 20], 'Seconds added to the average wait', x => x.wait_mean, x => x.wait_lo, x => x.wait_hi, 'neutral') +
        plot(172, 270, 1.2, [0, .5, 1], 'Rides lost per 100', x => -x.completion_mean, x => -x.completion_hi, x => -x.completion_lo, 'miss') +
        F.map((x, k) => w < 520 && k !== i && ![0, 2, 4].includes(k) && !(k === 7) ? '' : (Math.abs(X(x.fleet) - X(F[i].fleet)) < 44 && k !== i) || (x.fleet === 6500 && k !== i) ? '' : T(X(x.fleet), 290, f(x.fleet), 'middle', k === i ? 'name' : '')).join('')));
      const x = F[i];
      say.innerHTML = `<b>${f(x.fleet)} cars at the start</b><p>Splitting adds ${f(x.wait_mean, 1)} seconds to the average wait (${range(x.wait_lo, x.wait_hi, 1)}) and loses ${f(-x.completion_mean, 2)} rides in every 100 (${range(-x.completion_hi, -x.completion_lo, 2)}).</p>`;
      value(top, i, F.length, say);
      // Twelve evenings, linked between the two rules. The window has the same height at every fleet, so slopes compare.
      const n = days[i], half = (w - 24) / 2, hh = 210, y0 = 40, y1 = 176;
      const panel = (x0, k, name, fmt, a, b) => {
        const v = n.flatMap(d => d[k]), mid = (Math.min(...v) + Math.max(...v)) / 2, Y = lin(mid - spans[k] / 2, mid + spans[k] / 2, y1, y0);
        const p = x0 + (w < 520 ? 48 : 74), q = x0 + half - (w < 520 ? 48 : 74), on = day === null ? null : n[day];
        const A = on ? on[k][0] : a, B = on ? on[k][1] : b;
        return T(x0, 14, name, 'start', 'name') + V(p, y0 - 4, y1 + 4, 'grid') + V(q, y0 - 4, y1 + 4, 'grid') + T(p, hh - 6, 'Pooled', 'middle') + T(q, hh - 6, 'Split', 'middle') +
          n.map((d, j) => `<g class="day${j === day ? ' on' : ''}"><path d="M${p} ${Y(d[k][0])}L${q} ${Y(d[k][1])}"/>${dot(p, Y(d[k][0]), 4, 'hollow')}${dot(q, Y(d[k][1]), 4, 'full')}</g>`).join('') +
          (on ? '' : `<g class="avg"><path d="M${p} ${Y(a)}L${q} ${Y(b)}"/>${dot(p, Y(a), 6, 'hollow')}${dot(q, Y(b), 6, 'full')}</g>`) +
          T(p - 12, Y(A) + 5, fmt(A), 'end', 'name') + T(q + 12, Y(B) + 5, fmt(B), 'start', 'name');
      };
      S2 = { half, n, y0, y1 };
      pair.replaceChildren(svg(w, hh, panel(0, 'wait', w < 520 ? 'Average wait' : 'Average wait, minutes', mmss, x.wait_0, x.wait_1) + panel(half + 24, 'done', 'Rides completed', pct, x.completion_0, x.completion_1)));
      const d = day === null ? null : n[day];
      who.innerHTML = d ? `<b>${date(d.iso)}.</b> Wait ${mmss(d.wait[0])} pooled, ${mmss(d.wait[1])} split. Completed ${pct(d.done[0])} pooled, ${pct(d.done[1])} split.`
        : 'Each thin line is one evening. The heavy line is the average of all twelve.';
      value(pair, day ?? 0, 12, who.textContent);
    }
    const near = (x, y) => {
      const k = x < S2.half + 12 ? 'wait' : 'done', v = S2.n.flatMap(d => d[k]), mid = (Math.min(...v) + Math.max(...v)) / 2, Y = lin(mid - spans[k] / 2, mid + spans[k] / 2, S2.y1, S2.y0);
      const u = Math.max(0, Math.min(1, ((x - (k === 'done' ? S2.half + 24 : 0)) - 60) / (S2.half - 120)));
      return nearest(S2.n, d => Math.abs(Y(d[k][0] + (d[k][1] - d[k][0]) * u) - y));
    };
    const setI = k => { if (k !== i) { i = k; draw(); fig.refresh(); } };
    surface(top, { label: 'Starting fleet', pick: x => setI(nearest(F, v => Math.abs(X(v.fleet) - x))), key: stepper(() => i, setI, () => F.length) });
    const setDay = k => { if (k !== day) { day = k; draw(); } };
    surface(pair, { label: 'Evening', pick: (x, y) => setDay(near(x, y)), hover: (x, y) => setDay(near(x, y)), leave: () => setDay(null), key: k => k === 'Escape' && day !== null ? setDay(null) : stepper(() => day ?? -1, setDay, () => 12)(k) });
    fig.table(() => ({ head: ['Starting cars', 'Wait pooled', 'Wait split', 'Seconds added', '95% interval', 'Completed pooled', 'Completed split', 'Lost per 100', '95% interval'],
      rows: F.map(x => [f(x.fleet), mmss(x.wait_0), mmss(x.wait_1), f(x.wait_mean, 1), range(x.wait_lo, x.wait_hi, 1), pct(x.completion_0), pct(x.completion_1), f(-x.completion_mean, 2), range(-x.completion_hi, -x.completion_lo, 2)]) }));
    return draw;
  }

  // 1. Market shares. Every control is its own curve: the loss at each setting that was run, with the other two held still.
  function shares() {
    const fig = figure('A split costs least when drivers answer both apps',
      'Drag along any of the three curves. Each shows what one change does while the other two stay put.',
      'A snapshot exercise, separate from the evenings on the map. It takes the waiting riders and idle cars every five minutes, assigns apps at random and counts the matches lost at that moment. Driver shares were run within 20 points of the rider share.');
    let fleet = 4000, r = 45, d = 25, shared = 40;
    const all = () => D.surface.filter(x => x[0] === fleet), cell = (a, b, c) => D.surface.find(x => x[0] === fleet && x[1] === a && x[2] === b && x[3] === c);
    const say = html('', 'ev-share'), sets = html('', 'ev-three'), sw = seg('Starting cars', [[4000, '4,000 cars'], [6000, '6,000 cars']], () => fleet, v => { fleet = +v; draw(); fig.refresh(); });
    fig.el.append(say, sets, sw);
    const dials = [
      { name: 'Size of the first app', ends: ['Small', 'Large'], unit: x => `${x[1]}% of riders`, row: () => all().filter(x => x[3] === shared && x[2] - x[1] === d - r).sort((p, q) => p[1] - q[1]), x: c => c[1], dom: [0, 100] },
      { name: 'Its share of drivers', ends: ['Too few', 'Too many'], unit: x => `${x[2]}% of drivers`, row: () => all().filter(x => x[3] === shared && x[1] === r).sort((p, q) => p[2] - q[2]), x: c => c[2] - c[1], dom: [-20, 20], mid: 'Same as riders' },
      { name: 'Drivers on both apps', ends: ['None', 'All'], unit: x => `${x[3]}%`, row: () => all().filter(x => x[1] === r && x[2] === d).sort((p, q) => p[3] - q[3]), x: c => c[3], dom: [0, 100] },
    ].map(o => { const el = html('', 'ev-dial'), head = html('', 'ev-dialh'), plot = html('', 'ev-plot'); el.append(head, plot); sets.append(el); return { ...o, head, plot }; });
    const dots = (list, label) => `<div class="ev-dots"><span>${label}</span><div>${list.map(([k, c]) => `<i class="${c}"></i>`.repeat(k)).join('')}</div></div>`;
    function draw() {
      const c = cell(r, d, shared), N = 50, R = Math.round(r / 100 * N), both = Math.round(shared / 100 * N), A = Math.round((N - both) * d / 100);
      say.innerHTML = `<p class="ev-big"><b>${r}%</b> of riders and <b>${d}%</b> of drivers on one app${shared ? `, and <b>${shared}%</b> of drivers on both` : ''}. ${shared === 100 ? 'Splitting loses <b>nothing</b> at that moment.' : `Splitting loses <b>${f(c[4], 2)}</b> matches for every 100 riders waiting.`}</p>` +
        dots([[R, 'a'], [N - R, 'b']], 'Riders') + dots([[A, 'a car'], [both, 'ab car'], [N - both - A, 'b car']], 'Drivers') + (shared === 100 ? '' : `<p class="ev-read">95% interval ${range(c[5], c[6], 2)}.</p>`);
      const top = fleet === 4000 ? .75 : 1.45;
      for (const o of dials) {
        const w = o.plot.clientWidth || 260, h = 150, row = o.row(), X = lin(...o.dom, 12, w - 12), Y = lin(0, top, 112, 14), at = row.indexOf(c), P = row.map((x, i) => (i ? 'L' : 'M') + X(o.x(x)) + ' ' + Y(x[4])).join('');
        o.now = { X, row };
        o.head.innerHTML = `<b>${o.name}</b><span>${o.unit(c)}</span>`;
        o.plot.replaceChildren(svg(w, h, `<path class="fill" d="${P}L${X(o.x(row.at(-1)))} 112L${X(o.x(row[0]))} 112Z"/>` + H(112, 0, w, 'axis') + (o.mid ? V(X(0), 14, 112, 'grid') + T(X(0), 134, o.mid, 'middle') : '') + `<path class="trail" d="${P}"/>` +
          V(X(o.x(c)), Y(c[4]), 112, 'cursor') + dot(X(o.x(c)), Y(c[4]), 11, 'knob') + T(Math.max(20, Math.min(w - 20, X(o.x(c)))), Y(c[4]) - 18 < 12 ? Y(c[4]) + 30 : Y(c[4]) - 18, f(c[4], 2), 'middle', 'name') + T(0, 134, o.ends[0]) + T(w, 134, o.ends[1], 'end')));
        value(o.plot, at, row.length, `${o.unit(c)}. Loses ${f(c[4], 2)} per 100 waiting riders`);
      }
    }
    const put = c => { if (c && (c[1] !== r || c[2] !== d || c[3] !== shared)) { [, r, d, shared] = c; draw(); fig.refresh(); } };
    for (const o of dials) surface(o.plot, { label: o.name, pick: x => put(o.now.row[nearest(o.now.row, c => Math.abs(o.now.X(o.x(c)) - x))]), key: k => stepper(() => o.now.row.findIndex(x => x[1] === r && x[2] === d && x[3] === shared), i => put(o.now.row[i]), () => o.now.row.length)(k) });
    fig.table(() => ({ head: ['Riders on first app', 'Drivers on first app', 'Lost per 100 waiting', '95% interval'], rows: all().filter(x => x[3] === shared).map(c => [c[1] + '%', c[2] + '%', f(c[4], 2), range(c[5], c[6], 2)]) }));
    return draw;
  }

  // 2. One more driver
  function drivers() {
    const M = LAB.moves, fig = figure('A new driver’s trips overstate what the city gains',
      'We added ten cars to one area at 17:00 and followed the next two hours. Some of their riders would have got another car anyway.',
      'Averages for ten added cars, over all 61 areas and 118 evenings. The 61 intervals are not adjusted for looking at many areas at once, so read the order loosely.');
    let fleet = 'a', i = 0, Z, X;
    const Q = { a: M.p3m, b: M.p3 }, Zs = Object.fromEntries(Object.entries(Q).map(([k, q]) => [k, Object.entries(q.areas).map(([zone, v]) => ({ zone: +zone, city_trips: v.net, city_trips_lo: v.lo, city_trips_hi: v.hi, own_trips: v.own, one: v.one })).sort((a, b) => a.city_trips - b.city_trips)]));
    const hollow = z => z.city_trips_lo <= 0 && z.city_trips_hi >= 0, name = z => LAB.world.zones[z.zone]?.name || 'Zone ' + z.zone;
    const sw = seg('Starting cars', [['a', `${f(M.match)} cars`], ['b', `${f(M.main)} cars`]], () => fleet, v => { const id = Z[i].zone; fleet = v; Z = Zs[v]; i = Z.findIndex(z => z.zone === id); draw(); fig.refresh(); });
    const bars = html('', 'ev-gap'), rank = html('', 'ev-plot'), foot = html('', 'ev-foot'), read = html('', 'ev-say'), go = html('<button type="button">Add ten drivers here</button>', 'ev-go').firstChild;
    go.className = 'btn'; foot.append(read, go); fig.el.append(sw, bars, rank, foot);
    Z = Zs[fleet]; i = Z.length - 1;
    go.onclick = () => S.set({ scene: 'drivers', drop: Z[i].zone });
    function draw() {
      const w = fig.el.clientWidth, a = Q[fleet], n = Z.length, share = a.net / a.own * 100;
      bars.innerHTML = `<p class="ev-big">Ten new drivers make <b>${f(a.own, 0)}</b> trips. The city gains <b>${f(a.net, 0)}</b>.</p><div><i class="new" style="width:${share}%"><b>${f(a.net, 0)}</b> more rides</i><i class="was" style="width:${100 - share}%"><b>${f(Math.round(a.own) - Math.round(a.net), 0)}</b> taken from other cars</i></div>`;
      const top = Math.max(...Z.map(z => z.city_trips_hi)) * 1.04, low = Math.min(0, ...Z.map(z => z.city_trips_lo)) * 1.04;
      const y0 = 34, y1 = 206, Y = lin(low, top, y1, y0);
      X = lin(0, n - 1, 34, w - 8);
      rank.replaceChildren(svg(w, 232, T(0, 14, 'Extra rides for the city from ten cars, by area', 'start', 'name') + [0, 10, 20, 30, 40].filter(v => v < top).map(v => H(Y(v), 26, w, v ? 'grid' : 'axis') + T(16, Y(v) + 5, v, 'end')).join('') + V(X(i), y0 - 6, y1, 'cursor') +
        Z.map((z, k) => V(X(k), Y(z.city_trips_lo), Y(z.city_trips_hi), 'ci' + (k === i ? ' on' : '')) + dot(X(k), Y(z.city_trips), (k === i ? 6 : 3.5) - (w < 520 && k !== i ? 1 : 0), hollow(z) ? 'ride hollow' : 'ride')).join('') +
        T(26, 226, 'Lowest') + T(w, 226, 'Highest', 'end')));
      const z = Z[i], none = Z.filter(hollow).length;
      read.innerHTML = `<b>${name(z)}</b><p>${neg(z.city_trips, 0)} more rides for the city (${range(z.city_trips_lo, z.city_trips_hi, 0)}). The ten drivers make ${f(z.own_trips, 0)} trips.${hollow(z) ? ' The interval includes zero.' : ''}</p><p class="ev-read">${none ? `Hollow marks: ${none} of ${n} areas where the interval includes zero.` : `None of the ${n} intervals includes zero.`}</p>`;
      value(rank, i, n, `${name(z)}, ${neg(z.city_trips, 1)} more rides from ten cars, ${range(z.city_trips_lo, z.city_trips_hi, 1)}`);
    }
    const set = k => { if (k !== i) { i = k; draw(); LAB.map.zone(Z[i].zone, { alpha: 1 }); } };
    surface(rank, { label: 'Area', pick: x => set(Math.max(0, Math.min(Z.length - 1, Math.round(X.inv(x))))), key: stepper(() => i, set, () => Z.length) });
    fig.table(() => ({ head: ['Area', 'Extra city rides, ten cars', '95% interval', 'Their own trips'], rows: [...Z].reverse().map(z => [name(z), neg(z.city_trips, 1), range(z.city_trips_lo, z.city_trips_hi, 1), f(z.own_trips, 1)]) }));
    return draw;
  }

  // 4. Predictions against their pass lines
  function predictions() {
    const fig = figure('Four predictions. Three held and one reversed',
      'We wrote these down before the runs, with the line each had to clear. Where two fleet sizes are shown, the outcome is for the first.',
      'Small dots are single evenings. Bars are 95% intervals of the average. The shaded side of each line is a pass.');
    const g = k => D.fragmentation[k], days = (k, key) => D.fragmentDays[k].map(x => [x.day, x[key]]);
    const M = LAB.moves, since = d => Math.round((Date.parse(d) - Date.UTC(2024, 0, 1)) / 864e5);
    const a = g(4000), at4 = D.atlas[4000], P = [
      { q: 'Splitting by app loses more riders than removing the same number of links at random', out: 'Supported', line: 0, side: 1, d: 1, unit: 'Extra matches lost per evening',
        say: `By app, ${f(a.app_loss.mean, 1)} matches were lost over 24 moments of an average evening. At random, ${f(a.random_loss.mean, 1)}.`,
        rows: ['4000', '6000'].map(k => ({ n: `${f(+k)} cars`, m: g(k).H1.mean, ci: g(k).H1.interval, days: days(k, 'H1') })) },
      { q: 'Areas with the fewest idle cars per waiting rider lose the most', out: 'Reversed', line: 0, side: 1, d: 2, unit: 'Scarce areas minus plentiful areas, per 100 waiting riders',
        say: `The third of areas with the most idle cars per rider lost ${f(a.high_per100.mean, 2)} matches per 100 waiting riders. The third with the fewest lost ${f(a.low_per100.mean, 2)}.`,
        rows: ['4000', '6000'].map(k => ({ n: `${f(+k)} cars`, m: g(k).H2.mean, ci: g(k).H2.interval, days: days(k, 'H2') })) },
      { q: 'A new driver completes more trips than the city gains', out: M.p3.verdict === 'held' ? 'Held' : 'Not cleared', line: 1, side: -1, d: 2, unit: 'City gain as a share of the drivers’ own trips',
        say: `The first run, on 12 evenings with 4,000 cars, gave ${f(at4.ratio, 2)} (${range(...at4.interval, 2)}) and could not settle it. This run has ${M.p3.daily.filter(d => d[2]).length} evenings the study had never touched, with traffic in and out of Manhattan taken from the records. The verdict was fixed in advance at ${f(M.main)} cars. With ${f(M.match)}, where cars are scarcer, the city keeps more of each trip.`,
        rows: [M.p3, M.p3m].map(q => ({ n: `${f(q.fleet)} cars`, m: q.ratio, ci: q.interval, days: q.daily.filter(d => d[2]).map(d => [since(d[0]), d[1]]) })) },
      { q: 'One moment ranks areas like the two-hour simulation does', out: 'Met', line: .5, side: 1, d: 3, unit: 'Rank agreement, where 1 is the same order', dom: [0, 1],
        say: `Agreement was ${f(D.gain[4000].spearman, 3)} against a line of 0.5. With 6,000 cars it was ${f(D.gain[6000].spearman, 3)}, below the line. No interval was computed.`,
        rows: ['4000', '6000'].map((k, j) => ({ n: `${f(+k)} cars`, x: j, m: D.gain[k].spearman })) },
    ];
    const iso = new Proxy({}, { get: (_, d) => new Date(Date.UTC(2024, 0, 1 + +d)).toISOString().slice(0, 10) });
    const parts = P.map(p => {
      const el = html(`<div class="ev-pq"><h4>${p.q}</h4><b>${p.out}</b></div><p>${p.say}</p>`, 'ev-pred'), plot = html('', 'ev-plot'), read = html('', 'ev-read');
      el.append(plot, read); fig.el.append(el);
      const all = p.rows.flatMap((r, ri) => (r.days || [[null, r.m]]).map(([day, v]) => ({ ri, day, v }))).sort((x, y) => x.ri - y.ri || x.v - y.v);
      let on = null, X;
      const v = [...all.map(x => x.v), ...p.rows.flatMap(r => r.ci || []), p.line], pad = (Math.max(...v) - Math.min(...v)) * .06, dom = p.dom || [Math.min(...v) - pad, Math.max(...v) + pad];
      const y = ri => 40 + ri * 44;
      function draw() {
        const w = fig.el.clientWidth, L = w < 520 ? 52 : 112, h = 128;
        X = lin(...dom, L + 6, w - 6);
        const x = X(p.line), lab = `Pass ${p.side > 0 ? 'above' : 'below'} ${p.line}`;
        plot.replaceChildren(svg(w, h, `<rect class="pass" x="${p.side > 0 ? x : L}" y="20" width="${p.side > 0 ? w - x : x - L}" height="88"/>` + `<path class="line" d="M${x} 20V108"/>` + T(x, 13, lab, x > w - 60 ? 'end' : x < 60 ? 'start' : 'middle', 'name') +
          p.rows.map((r, ri) => { const yy = y(ri); return (w < 520 ? T(0, yy + 5, r.n.replace(' cars', ''), 'start', ri ? '' : 'name') : T(0, yy + (r.x ? -3 : 5), r.n, 'start', ri ? '' : 'name') + (r.x ? T(0, yy + 14, 'exploratory') : '')) +
            all.filter(q => q.ri === ri && q.day !== null).map(q => dot(X(q.v), yy, on === q ? 6 : 3, on === q ? 'eve on' : 'eve')).join('') +
            (r.ci ? H(yy, X(r.ci[0]), X(r.ci[1]), 'int' + (ri ? ' second' : '')) : '') + dot(X(r.m), yy, 7, ri ? 'est second' : 'est'); }).join('') +
          T((L + w) / 2, h - 4, p.unit, 'middle')));
        const rest = p.rows.map(r => `${r.n}${r.x ? ', exploratory' : ''}: ${neg(r.m, p.d)}${r.ci ? ` (${range(...r.ci, p.d)})` : ''}`).join('. ') + '.';
        read.textContent = on ? (on.day === null ? `${p.rows[on.ri].n}: ${neg(on.v, p.d)}` : `${date(iso[on.day])}, ${p.rows[on.ri].n}: ${neg(on.v, p.d)}`) : rest;
        value(plot, on ? all.indexOf(on) : 0, all.length, read.textContent);
      }
      const set = q => { if (q !== on) { on = q; draw(); } }, pick = (px, py) => { const ri = py < 66 ? 0 : 1, row = all.filter(q => q.ri === ri); set(row[nearest(row, q => Math.abs(X(q.v) - px))]); };
      surface(plot, { label: p.unit, pick, hover: pick, leave: () => set(null), key: stepper(() => on ? all.indexOf(on) : -1, k => set(all[k]), () => all.length) });
      plot.addEventListener('blur', () => set(null));
      return draw;
    });
    fig.table(() => ({ head: ['Prediction', 'Cars', 'Measure', 'Estimate', '95% interval', 'Line'], rows: P.flatMap(p => p.rows.map(r => [p.q, r.n.replace(' cars', '') + (r.x ? ', exploratory' : ''), p.unit, neg(r.m, p.d), r.ci ? range(...r.ci, p.d) : 'None', `${p.side > 0 ? 'Above' : 'Below'} ${p.line}`])) }));
    return () => parts.forEach(d => d());
  }

  const draw = () => { if (D && !sheet.hidden) for (const d of figs) d(); };
  function load() {
    return loaded ||= LAB.data.load('evidence').then(x => {
      D = x.meta; body.replaceChildren(); figs = [shares(), drivers(), fleets(), predictions()]; draw();
    }).catch(e => { loaded = null; console.error(e); body.innerHTML = '<p class="ev-lead">The evidence could not be loaded. Close this and try again.</p>'; });
  }
  function show() {
    const open = st.scene === 'evidence';
    if (open === sheet.classList.contains('open')) return;
    if (open) {
      sheet.hidden = false; void sheet.offsetWidth; sheet.classList.add('open'); sheet.focus({ preventScroll: true });
      load().then(draw);
    } else {
      const had = sheet.contains(document.activeElement); sheet.classList.remove('open'); LAB.map.zone(null);
      setTimeout(() => { if (st.scene !== 'evidence') sheet.hidden = true; LAB.shell.insets(); }, LAB.reduced() ? 0 : 420);
      if (had) document.querySelector(`.sh-nav [data-scene="${st.scene}"]`)?.focus({ preventScroll: true });
    }
  }
  function init() {
    sheet = document.createElement('article');
    sheet.className = 'ev'; sheet.hidden = true; sheet.tabIndex = -1; sheet.setAttribute('aria-labelledby', 'ev-h');
    sheet.innerHTML = `<header><h2 id="ev-h">Beyond one evening</h2><p class="ev-lead">The map shows 6 February. These figures use twelve Tuesday to Thursday evenings from 6 to 29 February 2024, all simulated from recorded trips.</p></header><div class="ev-figs"><p class="ev-lead">Loading the figures</p></div>`;
    const x = document.createElement('button');
    x.type = 'button'; x.className = 'ev-close btn icon'; x.setAttribute('aria-label', 'Close evidence'); x.innerHTML = '<svg viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>';
    x.onclick = () => S.set({ scene: 'evening' });
    sheet.prepend(x); body = sheet.querySelector('.ev-figs');
    document.getElementById('ui').append(sheet);
    let w = 0; new ResizeObserver(() => { if (body.clientWidth !== w) { w = body.clientWidth; draw(); } }).observe(body);
    S.on(['scene'], show); show();
  }
  LAB.evidence = { init };
})();
