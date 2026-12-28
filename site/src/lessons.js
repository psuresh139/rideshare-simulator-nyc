// The teaching figures. Each one is drawn from data/moves.js or worked out here, so nothing on them is typed in twice.
(() => {
  const $ = id => document.getElementById(id), M = LAB.moves, G = LAB.gates, C = LAB.content;
  const F = M.middle, A = M.at, SIZES = M.sizes, HI = SIZES.at(-1), LO = SIZES[0];
  // One switch for how many cars are out, used wherever the answer depends on it.
  function sizes(id, pick) {
    $(id).innerHTML = SIZES.map(f => `<button data-f="${f}" aria-pressed="${f === F}">${n(f)} cars</button>`).join('');
    $(id).onclick = e => { const f = +e.target.dataset?.f; if (!f) return; for (const b of $(id).children) b.setAttribute('aria-pressed', +b.dataset.f === f); pick(f); };
  }
  const n = (x, d = 0) => Math.abs(x).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const signed = (x, d = 0) => (+x.toFixed(d) > 0 ? '+' : +x.toFixed(d) < 0 ? '−' : '') + n(x, d);
  const press = (on, ...ids) => ids.forEach(id => $(id).setAttribute('aria-pressed', id === on));
  const wide = el => el.clientWidth || 600;
  const T = (x, y, s, a = 'start', c = '') => `<text x="${x}" y="${y}" text-anchor="${a}" class="${c}">${s}</text>`;
  const svg = (el, h, inner, label) => { const w = wide(el); el.innerHTML = `<svg viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="${label}">${inner}</svg>`; };
  const redraw = [];

  // ---------- why people went without ----------
  const rider = (x, y, got, c = 'ink') => `<circle cx="${x}" cy="${y}" r="9" fill="${got ? `var(--${c})` : 'none'}" stroke="var(--${c})" stroke-width="3.5"/>`;
  const car = (x, y, c = 'ink') => `<rect x="${x - 9}" y="${y - 9}" width="18" height="18" rx="3" fill="var(--${c})"/>`;
  const ln = (x, y, u, v, c = '') => `<path class="${c}" d="M${x} ${y}L${u} ${v}"/>`;
  const art = [
    ln(24, 20, 146, 50, 'm') + ln(24, 50, 146, 50) + ln(24, 80, 146, 50) + rider(20, 20, 1, 'blue') + rider(20, 50, 0, 'blue') + rider(20, 80, 0, 'blue') + car(150, 50, 'blue'),
    ln(24, 50, 146, 26, 'x') + ln(24, 50, 146, 74, 'x') + rider(20, 50, 0, 'blue') + car(150, 26, 'red') + car(150, 74, 'red'),
    `<path class="x" d="M112 12a96 96 0 0 1 0 76"/>` + T(100, 54, '8 min', 'end') + rider(20, 50, 0, 'blue') + car(158, 50, 'blue'),
  ];
  $('reasons').innerHTML = C.reasons.map(([k, h, w], i) => `<div><svg viewBox="0 0 180 100" aria-hidden="true">${art[i]}</svg><b>${n(k)}</b><strong>${h}</strong><p>${w}</p></div>`).join('');

  // ---------- six riders, six cars: matching worked out live ----------
  const RA = [0, 0, 0, 1, 1, 1], CA = [1, 0, 0, 0, 0, 1];
  const L = [[0, 0], [0, 1], [0, 2], [1, 0], [1, 1], [1, 2], [1, 3], [2, 0], [2, 1], [2, 2], [2, 3], [3, 2], [3, 3], [3, 4], [3, 5], [4, 3], [4, 4], [4, 5], [5, 4], [5, 5]];
  const CUT = L.filter(([r, c]) => RA[r] !== CA[c]).length;
  function match(links) {
    const own = Array(6).fill(-1), go = (r, seen) => links.some(([a, c]) => a === r && !seen.has(c) && (seen.add(c), own[c] < 0 || go(own[c], seen)) && (own[c] = r, true));
    for (let r = 0; r < 6; r++) go(r, new Set());
    return own;
  }
  const tally = [];
  function toy(mode) {
    press('t-' + mode, 't-all', 't-random', 't-app');
    let keep = L;
    if (mode === 'app') keep = L.filter(([r, c]) => RA[r] === CA[c]);
    if (mode === 'random') { const mix = L.map(l => [Math.random(), l]).sort((a, b) => a[0] - b[0]).map(x => x[1]); keep = mix.slice(CUT); }
    const own = match(keep), got = own.filter(r => r >= 0).length, s = $('toy'), w = s.clientWidth, h = s.clientHeight, x0 = w * .24, x1 = w * .76, y = i => 42 + (h - 60) * (i + .5) / 6;
    if (mode === 'random') tally.push(got);
    s.innerHTML = T(x0, 18, 'Riders', 'middle', 'h') + T(x1, 18, 'Cars', 'middle', 'h') + L.filter(l => !keep.includes(l)).map(([r, c]) => ln(x0, y(r), x1, y(c), 'ln x')).join('') + keep.map(([r, c]) => ln(x0, y(r), x1, y(c), 'ln ' + (own[c] === r ? 'm' : ''))).join('')
      + RA.map((a, r) => `<circle cx="${x0}" cy="${y(r)}" r="12" fill="${own.includes(r) ? `var(--${a ? 'red' : 'blue'})` : 'var(--paper)'}" stroke="var(--${a ? 'red' : 'blue'})" stroke-width="4.5"/>`).join('') + CA.map((a, c) => `<rect x="${x1 - 12}" y="${y(c) - 12}" width="24" height="24" rx="4" fill="var(--${a ? 'red' : 'blue'})"/>`).join('');
    $('t-title').textContent = got === 6 ? 'All six riders get a car' : `${['No', 'One', 'Two', 'Three', 'Four', 'Five'][got]} of six riders get a car`;
    $('t-sub').textContent = mode === 'all' ? `One pool, ${L.length} possible pairings.` : mode === 'app' ? `Two apps remove ${CUT} of the ${L.length} pairings.` : `${CUT} of the ${L.length} pairings removed at random.`;
    const k = tally.length;
    $('t-tally').textContent = k ? `Your ${k === 1 ? 'random cut' : k + ' random cuts'}: ${k === 1 ? '' : 'on average '}${n(tally.reduce((a, b) => a + b) / k, k === 1 ? 0 : 1)} matched. By app: 4, every time.` : 'By app: 4 matched, every time.';
  }
  for (const m of ['all', 'random', 'app']) $('t-' + m).onclick = () => toy(m);
  redraw.push(() => toy($('t-app').getAttribute('aria-pressed') === 'true' ? 'app' : 'all'));

  // ---------- the same test on real evenings ----------
  LAB.versus = ev => {
    $('versus').innerHTML = ['4000', '6000'].map(f => {
      const q = ev.fragmentation[f], r = q.random_loss.mean, a = q.app_loss.mean, w = v => v / 36 * 100;
      return `<div><span>${n(+f)} cars at the start</span><p><i class="rnd" style="width:${w(r)}%"></i><b>${n(r)}</b> cut at random</p><p><i class="app" style="width:${w(a)}%"></i><b>${n(a)}</b> cut by app</p></div>`;
    }).join('');
  };

  // ---------- own trips against the city's gain ----------
  function gap() {
    const T10 = SIZES.map(f => A[f].ten), mid = A[F].ten;
    $('o-own').textContent = n(mid.own); $('o-net').textContent = n(mid.net); $('o-cars').textContent = n(F);
    const max = Math.max(...T10.map(q => q.own)) * 1.02, row = (q, f) => {
      const o = q.own / max * 100, g = q.net / max * 100;
      const slim = g < 25, more = `${n(q.net)} more ${Math.round(q.net) === 1 ? 'ride' : 'rides'} in the city`;   // a thin bar has no room for its label
      return `<div><span>${f} cars at the start${slim ? `: ${more}` : ''}</span><div class="bar2"><i class="new${slim ? ' slim' : ''}" style="width:${g}%">${slim ? '' : `<b>${n(q.net)}</b> <em>more rides in the city</em>`}</i><i class="was" style="width:${o - g}%"><b>${n(Math.round(q.own) - Math.round(q.net))}</b> <em>taken from other cars</em></i></div></div>`;
    };
    $('gap').innerHTML = T10.map(q => row(q, n(q.fleet))).join('') + `<p>Of every 10 trips a new driver makes, about ${n(mid.ratio * 10, 1)} are extra for the city with ${n(F)} cars out. With ${n(LO)} it is ${n(A[LO].ten.ratio * 10, 1)}, and with ${n(HI)} it is ${n(A[HI].ten.ratio * 10, 1)}. The more cars there already are, the more a new driver takes from the others.</p>`;
  }

  // ---------- how much the headline depends on what we assumed ----------
  const U = M.sure, SHIFT = { patience: { 300: 'Riders give up after 5 minutes, not 10', 900: 'Riders give up after 15 minutes, not 10' }, reach: { 360: 'No pickup longer than 6 minutes, not 8', 600: 'Pickups of up to 10 minutes, not 8' }, step: { 5: 'Match every 5 seconds, not 10', 30: 'Match every 30 seconds, not 10' } };
  function sure() {
    const el = $('s-fleet'), w = wide(el), K = Object.keys(U.fleets).map(Number), big = w < 480, h = 470, X = k => 52 + (w - 84) * (k - K[0]) / (K.at(-1) - K[0]);
    const top = Math.ceil(Math.max(...K.map(k => U.fleets[k].interval[1])) / 100) * 100, Y = v => 262 - v / top * 226, q = K.map(k => U.fit[k]), P = v => 440 - (v - 100) / 300 * 118;
    const path = (f, a = K) => a.map((k, i) => (i ? 'L' : 'M') + X(k) + ' ' + f(k)).join(''), rec = q[0].recorded_median, pk = K.reduce((a, b) => U.fleets[b].rides > U.fleets[a].rides ? b : a), at = U.fleets[pk];
    svg(el, h, Array.from({ length: top / 100 + 1 }, (_, i) => i * 100).map(v => `<path class="${v ? 'grid' : 'zero'}" d="M44 ${Y(v)}H${w}"/>${T(38, Y(v) + 5, v, 'end', 'ax')}`).join('')
      + `<path class="band" d="${path(k => Y(U.fleets[k].interval[1]))}${path(k => Y(U.fleets[k].interval[0]), K.slice().reverse()).replace('M', 'L')}Z"/><path class="rides" d="${path(k => Y(U.fleets[k].rides))}"/>`
      + K.flatMap(k => U.fleets[k].seeds.map(v => `<circle class="draw" cx="${X(k)}" cy="${Y(v)}" r="3"/>`)).join('')
      + `<path class="here" d="M${X(pk)} ${Y(at.rides) + 14}V446"/><circle cx="${X(pk)}" cy="${Y(at.rides)}" r="10" fill="var(--red)"/>${T(X(pk) + 16, Y(at.interval[1]) - 8, n(at.rides), 'start', 'big')}`
      + T(X(K[0]), Y(U.fleets[K[0]].interval[1]) - 10, n(U.fleets[K[0]].rides), 'start', 'nm') + T(X(K.at(-1)), Y(U.fleets[K.at(-1)].interval[1]) - 10, n(U.fleets[K.at(-1)].rides), 'end', 'nm')
      + T(0, 300, 'Typical wait for the car, in seconds', 'start', 'nm') + [200, 300, 400].map(v => `<path class="grid" d="M44 ${P(v)}H${w}"/>${T(38, P(v) + 5, v, 'end', 'ax')}`).join('')
      + `<path class="rec" d="M44 ${P(rec)}H${w}"/><path class="sim" d="${path(k => P(U.fit[k].pickup_median))}"/>` + T(w, P(rec) - 9, `On record: ${n(rec)}`, 'end', 'nm red') + T(X(K.at(-2)), P(U.fit[K.at(-2)].pickup_median) + 24, 'Simulated', 'end', 'nm blue')
      + K.map(k => T(X(k), 466, big ? k / 1000 + 'k' : n(k), 'middle', k === pk ? 'nm' : 'ax')).join(''), `Rides lost to the split, highest in the middle. ${K.map(k => `${n(k)} cars: ${n(U.fleets[k].rides)}`).join(', ')}.`);
  }
  let sf = F;
  function shift() {
    const at = U.fleets[sf], rows = [['Nothing changed', at], ...U.starts.filter(v => v.fleet === sf).map(v => [v.start === 'even' ? 'First cars spread evenly over the areas' : 'First cars wait where people ask', v]), ...U.limits.filter(v => v.fleet === sf).map(v => { const k = v.patience !== 600 ? 'patience' : v.reach !== 480 ? 'reach' : 'step'; return [SHIFT[k][v[k]], v]; })];
    const max = Math.max(...[...Object.values(U.fleets), ...U.starts, ...U.limits].map(v => v.interval[1])) * 1.02, c = v => Math.max(0, v / max * 100) + '%';
    $('s-shift').innerHTML = rows.map(([t, v]) => `<div><span>${t}</span><div class="run"><i style="left:${c(v.interval[0])};width:${c(v.interval[1] - v.interval[0])}"></i><u style="left:${c(v.rides)}"></u></div><b>${n(v.rides)}</b></div>`).join('');
    const quick = U.limits.find(v => v.fleet === sf && v.patience === 300);
    $('s-shift-lead').textContent = `Rides lost to the split each evening, with the 95% interval over 94 evenings. ${quick ? `Patience matters most: if riders give up after 5 minutes, the loss goes from ${n(at.rides)} to ${n(quick.rides)}.` : ''}`;
  }
  sizes('s-size', f => { sf = f; shift(); });

  // ---------- how one more car can mean fewer rides ----------
  // Checked by running this example through the dispatch rule: 4 rides and 17 minutes without the new car, 2 rides and 58 with it.
  const RIDES = [[0, 8], [8, 50], [14, 3], [19, 3], [24, 3]];
  function tale() {
    const el = $('tale'), w = wide(el), x = m => 4 + m / 62 * (w - 8), row = (y, name, trips) => T(4, y - 9, name, 'start', 'nm') + `<path class="lane" d="M4 ${y + 17}H${w - 4}"/>` + trips.map(([i, at, m]) => `<g class="${i === 1 ? 'long' : ''}"><rect x="${x(at)}" y="${y}" width="${Math.max(12, x(at + m) - x(at) - 2)}" height="34" rx="3"/>${T((x(at) + x(at + m)) / 2, y + 23, i + 1, 'middle', 'on')}</g>`).join('');
    const lost = (y, list, t) => list.map(i => `<circle class="lost" cx="${x(RIDES[i][0]) + 12}" cy="${y}" r="10"/>${T(x(RIDES[i][0]) + 12, y + 5, i + 1, 'middle')}`).join('') + T(x(RIDES[list.at(-1)][0]) + 32, y + 5, t);
    svg(el, 372, T(4, 18, 'Without the new car: 4 rides, 17 minutes', 'start', 'hd') + row(48, 'Car A', [[0, 4, 8], [2, 14, 3], [3, 19, 3], [4, 24, 3]]) + lost(106, [1], 'no car in time')
      + T(4, 168, 'With the new car: 2 rides, 58 minutes', 'start', 'hd') + row(198, 'New car', [[0, 1, 8], [1, 9, 50]]) + row(262, 'Car A, still parked too far away', []) + lost(320, [2, 3, 4], 'no car in time')
      + [0, 15, 30, 45, 60].map(m => T(x(m), 364, m ? m + ' min' : '0', m === 60 ? 'end' : m ? 'middle' : 'start', 'ax')).join(''), 'Without the new car one car completes four short rides. With it, the new car takes a fifty-minute trip and three short rides are missed.');
  }

  // ---------- place or luck ----------
  function luck() {
    const el = $('luck'), w = wide(el), Q = Object.entries(A[F].ten.areas).map(([z, a]) => ({ z, ...a })).sort((a, b) => a.net - b.net), h = 330, top = 20, bot = h - 34;
    const lo = Math.min(-10, ...Q.map(a => a.one[0])), hi = Math.max(...Q.map(a => a.one[1])), Y = v => bot - (v - lo) / (hi - lo) * (bot - top), X = i => 34 + (w - 42) * (i + .5) / Q.length;
    const name = z => LAB.world.zones?.[z]?.name || '';
    svg(el, h, [0, 25, 50].filter(v => v < hi).map(v => `<path class="${v ? 'grid' : 'zero'}" d="M30 ${Y(v)}H${w}"/>${T(24, Y(v) + 5, v ? '+' + v : '0', 'end', 'ax')}`).join('') + Q.map((a, i) => `<path class="one" d="M${X(i)} ${Y(a.one[0])}V${Y(a.one[1])}"/><circle class="avg" cx="${X(i)}" cy="${Y(a.net)}" r="${w < 500 ? 2.6 : 4}"><title>${name(a.z)}: ${signed(a.net)} on average, ${signed(a.one[0])} to ${signed(a.one[1])} on most evenings</title></circle>`).join('')
      + T(30, h - 8, name(Q[0].z)) + T(w, h - 8, name(Q.at(-1).z), 'end'), 'Average gain for each of 61 areas, with the much wider range of single evenings behind it');
  }

  // ---------- what trips paid ----------
  function pay() {
    const el = $('pay'), w = wide(el), h = 370, b = G.bins, X = i => 46 + (w - 62) * i / 5, Y = v => 318 - (v - .5) / .66 * 280;
    const S = [['ride_minute', 'Rider in the car', 'ink'], ['with_pickup', 'Plus the drive to the rider', 'blue'], ['with_return', 'Plus coming home empty, as often as it happens', 'red']], lab = ['Under 10', '10–20', '20–30', '30–40', '40–50', '50+'];
    svg(el, h, [.6, .8, 1].map(v => `<path class="grid" d="M42 ${Y(v)}H${w}"/>${T(36, Y(v) + 5, '$' + v.toFixed(2), 'end', 'ax')}`).join('') + lab.map((t, i) => T(X(i), 342, w < 460 ? t.replace('Under ', '<') : t, i ? i === 5 ? 'end' : 'middle' : 'start', 'ax')).join('') + T(X(0), 364, 'Minutes with the rider', 'start', 'ax')
      + S.map(([k, , c]) => `<path d="${b.map((r, i) => (i ? 'L' : 'M') + X(i) + ' ' + Y(r[k])).join('')}" fill="none" stroke="var(--${c})" stroke-width="4" stroke-linejoin="round"/>` + b.map((r, i) => `<circle cx="${X(i)}" cy="${Y(r[k])}" r="5" fill="var(--${c})"><title>${lab[i]} minutes: $${r[k].toFixed(2)} a minute</title></circle>`).join('')).join('')
      + T(X(1) + 8, Y(b[1].ride_minute) - 14, S[0][1], 'start', 'nm') + T(w, Y(.745), S[1][1], 'end', 'nm blue') + T(X(0), Y(.585), w < 460 ? 'Plus empty trips home' : S[2][1], 'start', 'nm red'), 'Three lines of driver pay per minute by trip length');
  }

  // ---------- trips across the edge ----------
  const main = G.gates.filter(g => g.out > 300), total = k => G.gates.reduce((a, g) => a + g[k], 0);
  $('e-title').textContent = `Each evening ${n(Math.round(total('out') / 100) * 100)} riders leave Manhattan by car. ${n(Math.round(total('back') / 100) * 100)} come in.`;
  $('p-fine').textContent = `${n(G.bins.reduce((a, b) => a + b.trips, 0))} recorded trips from Manhattan, 17:00 to 19:00 on ${G.evenings} evenings, September 2023 to October 2024. Pay before tips. Empty trips home are counted at each gate’s own rate and assumed to take as long as the trip out. Time spent queueing at airports is not on record, so airport pay is a best case.`;
  $('gates').innerHTML = main.slice().sort((a, b) => b.out - a.out).map(g => `<div><strong>${g.name}</strong><p><b>${n(Math.min(999, g.chance * 100))}</b> riders come in for every 100 who leave</p><div><i style="width:100%"></i><i class="in" style="width:${Math.min(1.1, g.chance) / 1.1 * 100}%"></i></div></div>`).join('');
  const ends = [...main, { name: 'Stay in Manhattan', round_trip: G.manhattan.per_minute, here: 1 }].sort((a, b) => b.round_trip - a.round_trip);
  $('ends').innerHTML = ends.map(g => `<div class="${g.here ? 'here' : ''}"><span>${g.name}</span><div><i style="width:${g.round_trip * 100}%"></i><b>$${g.round_trip.toFixed(2)}</b></div></div>`).join('');

  LAB.edge = W => {
    // Gates sit round the island roughly where they are. Dots leave and arrive at the recorded rate, sped up.
    const at = { 'Newark': [-.03, .16, 125], 'Out of town': [.3, -.06, 246], 'Bronx': [1.02, .8, 42], 'LaGuardia': [.8, 1.1, 74], 'Queens': [.55, 1.14, 229], 'JFK': [.33, 1.14, 137], 'Brooklyn': [.06, 1.1, 209] };
    const up = { 'Newark': [-.02, .88, 125], 'Out of town': [-.02, .52, 246], 'Bronx': [.96, .08, 42], 'LaGuardia': [1, .27, 74], 'Queens': [1, .5, 229], 'JFK': [1, .68, 137], 'Brooklyn': [1, .985, 209] };
    const I = new LAB.Island($('edge-map'), { street: .5, inset: .16, onfit: place }); let seen = false, last = 0, t = 0;
    const still = matchMedia('(prefers-reduced-motion:reduce)').matches, dots = main.flatMap(g => [['out', 0], ['back', 1]].flatMap(([k, inn]) => Array.from({ length: Math.round(g[k] / 10) }, (_, i) => ({ g: g.name, inn, s: (i + .5 * inn + Math.random() * .8) / Math.round(g[k] / 10), o: Math.random() - .5 }))));
    function ends(I, name) {
      const [x, y, z] = (I.up ? up : at)[name], c = W.zones[z]?.center, a = c ? I.at(...c) : [I.w / 2, I.h / 2];
      return [a, [Math.max(34, Math.min(I.w - 34, x * I.w)), Math.max(26, Math.min(I.h - 26, y * I.h))]];
    }
    function place(I) { $('edge-names').innerHTML = main.map(g => { const [, b] = ends(I, g.name), l = b[0] < I.w * .12, r = b[0] > I.w * .88; return `<span class="${l ? 'l' : r ? 'r' : ''}" style="left:${b[0]}px;top:${b[1]}px"><b>${g.name}</b>${n(g.out)} out, ${n(g.back)} in</span>`; }).join(''); }
    I.draw = () => {
      const g = I.start(), css = { out: LAB.Island.ink('ink'), inn: LAB.Island.ink('blue'), line: LAB.Island.ink('rule') };
      for (const m of main) {
        const [a, b] = ends(I, m.name), dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy), u = [-dy / d, dx / d];
        for (const [k, inn] of [['out', 0], ['back', 1]]) {
          const wd = m[k] / 2300 * (I.up ? 15 : 24), side = (inn ? 1 : -1) * (wd / 2 + 2), p = q => [a[0] + dx * q + u[0] * side, a[1] + dy * q + u[1] * side];
          if (wd < .5) continue;
          g.globalAlpha = .13; g.strokeStyle = inn ? css.inn : css.out; g.lineWidth = wd; g.lineCap = 'butt'; g.beginPath(); g.moveTo(...p(0)); g.lineTo(...p(.86)); g.stroke(); g.globalAlpha = 1; g.fillStyle = inn ? css.inn : css.out; g.beginPath();
          for (const s of dots) if (s.g === m.name && s.inn === inn) { const f = (s.s + t) % 1, q = p((inn ? 1 - f : f) * .86), o = s.o * (wd - 3); g.moveTo(q[0] + u[0] * o + 1.9, q[1] + u[1] * o); g.arc(q[0] + u[0] * o, q[1] + u[1] * o, 1.9, 0, 7); }
          g.fill();
        }
      }
    };
    const step = now => { if (!seen) return; t += last ? Math.min(.05, (now - last) / 1000) / 9 : 0; last = now; I.draw(); requestAnimationFrame(step); };
    new IntersectionObserver(([e]) => { const was = seen; seen = e.isIntersecting && !still; last = 0; if (seen && !was) requestAnimationFrame(step); }).observe($('edge-map'));
    I.draw(); place(I); return I;
  };

  // ---------- drivers who refuse long trips ----------
  let both = 0, size = F;
  function refuse() {
    const k = +$('r-share').value, q = A[size].taste.find(t => t.both === both && t.picky === k / 4), z = A[size].taste.find(t => t.both === both && t.picky === 0), lab = ['Under 10 min', '10 to 20', '20 to 30', 'Over 30'];
    $('r-val').textContent = k * 25 + '%';
    const row = i => { const v = q.missed[i], o = z.missed[i], c = p => Math.min(100, p) + '%'; return `<div><span>${lab[i]}</span><div><i style="width:${c(v)}"></i><u style="left:${c(o)}"></u><b style="left:${v > 80 ? `calc(${c(v)} - 60px)` : c(Math.max(v, o))}" class="${v > 80 ? 'in' : ''}">${n(v, v < 10 ? 1 : 0)}%</b></div></div>`; };
    $('refuse').innerHTML = `<b>Riders who get no car, by length of trip</b>${[0, 1, 2, 3].map(row).join('')}<p>${k ? `The city completes ${n(Math.abs(q.rides - z.rides))} ${q.rides > z.rides ? 'more' : 'fewer'} rides an evening and ${n(Math.abs(q.minutes - z.minutes) / 60)} ${q.minutes > z.minutes ? 'more' : 'fewer'} hours of driving people. ${k < 4 ? `A driver who refuses averages $${n(q.who.picky.pay)} over the two hours, and one who takes everything $${n(q.who.rest.pay)}. ` : ''}The line marks the same riders when nobody refuses.` : 'Nobody refuses. Move the slider.'}</p>`;
  }
  $('r-share').oninput = refuse;
  for (const v of [0, 5]) $('r-' + v).onclick = () => { both = v / 10; press('r-' + v, 'r-0', 'r-5'); refuse(); };
  sizes('r-size', f => { size = f; refuse(); });

  $('ledger').innerHTML = C.ledger.map(([h, l]) => `<div><h3>${h}</h3><ul>${l.map(([a, b]) => `<li><strong>${a}</strong>${b}</li>`).join('')}</ul></div>`).join('');

  // ---------- moving ten drivers ----------
  LAB.moving = W => {
    const Z = A[F].moves.zones, at = Object.fromEntries(Z.map((z, i) => [z, i])), name = z => W.zones[z].name;
    let from = '116', to = '249', turn = 0, P = A[F].moves, all, lo, hi;
    const weigh = () => { all = Z.map(z => (P.gain[at[z]] + P.loss[at[z]]) / 2); lo = Math.min(...all); hi = Math.max(...all); };
    weigh();
    const I = new LAB.Island($('moves'), { street: .5, all: true, tint: id => id in at ? .04 + .5 * Math.max(0, (all[at[id]] - lo) / (hi - lo)) ** 1.4 : 0 });
    I.draw = () => {
      const g = I.start(), a = I.at(...W.zones[from].center), b = I.at(...W.zones[to].center), dx = b[0] - a[0], dy = b[1] - a[1], d = Math.hypot(dx, dy) || 1, r = 15, c = [(a[0] + b[0]) / 2 - dy * .18, (a[1] + b[1]) / 2 + dx * .18];
      const css = k => LAB.Island.ink(k), dir = Math.atan2(b[1] - c[1], b[0] - c[0]), e = [b[0] - Math.cos(dir) * (r + 4), b[1] - Math.sin(dir) * (r + 4)];
      if (d > 30) { g.strokeStyle = g.fillStyle = css('red'); g.lineWidth = 5; g.lineCap = 'round'; g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(...c, e[0] - Math.cos(dir) * 9, e[1] - Math.sin(dir) * 9); g.stroke(); g.beginPath(); g.moveTo(...e); for (const s of [2.6, -2.6]) g.lineTo(e[0] + Math.cos(dir + s) * 17, e[1] + Math.sin(dir + s) * 17); g.fill(); }
      for (const [p, k] of [[a, 0], [b, 1]]) { g.beginPath(); g.arc(...p, r, 0, 7); g.fillStyle = k ? css('red') : css('paper'); g.fill(); g.lineWidth = 4.5; g.strokeStyle = css('red'); g.stroke(); g.fillStyle = k ? css('paper') : css('ink'); g.font = '800 14px Overpass'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('10', p[0], p[1] + 1.5); }
    };
    const opts = Z.map(z => [name(z), z]).sort((a, b) => a[0].localeCompare(b[0])).map(([t, z]) => `<option value="${z}">${t.replace(/&/g, '&amp;')}</option>`).join('');
    $('m-from').innerHTML = $('m-to').innerHTML = opts;
    function show() {
      $('m-from').value = from; $('m-to').value = to; I.draw();
      const i = at[from], j = at[to], l = P.loss[i], g = P.gain[j], m = P.minutes[i][j], c = m * Math.max(0, P.cost), net = g - l - c, e = P.error;
      const cell = (v, t, k = '') => `<div class="${k}"><b>${v}</b><span>${t}</span></div>`;
      $('m-sum').innerHTML = from === to ? '<p>Pick two different areas.</p>' : cell(signed(g), `rides gained in and around ${name(to)}`) + cell(signed(-l), `rides lost by leaving ${name(from)}`) + cell(signed(-c), `rides lost while driving ${n(m)} minutes empty${P.cost > 0 ? '' : '. Too small to measure'}`) + cell(signed(net), Math.abs(net) < e ? 'net. Too close to zero to call' : 'net for the city, on average', 'net');
    }
    const note = f => { const a = A[f], g = a.g5.new, ci = `95% interval ${signed(g.interval[0], 1)} to ${signed(g.interval[1], 1)}`; $('m-fine').textContent = (g.interval[0] > 0 ? `With ${n(f)} cars out, the 100 best moves added ${n(g.mean, 1)} rides each on new evenings (${ci}). ${a.ends.downtown === 100 ? 'All of them end in Lower Manhattan.' : `${a.ends.north} start in Harlem or further north.`}` : `With ${n(f)} cars out, even the 100 best moves added almost nothing on new evenings (${signed(g.mean, 1)} rides, ${ci}). Almost every car is needed where it is, so each empty minute costs more. The sum above is also too hopeful here: real moves came out at about ${n(a.g4.slope * 100)}% of it.`) + ' On the map, ten cars are worth more in darker areas.'; };
    note(F);
    sizes('m-size', f => { note(f); P = A[f].moves; weigh(); I.fit(); show(); });
    $('m-from').onchange = v => { from = v.target.value; show(); }; $('m-to').onchange = v => { to = v.target.value; show(); };
    $('moves').onclick = v => { const b = $('moves').getBoundingClientRect(), z = W.zoneAt(...I.back(v.clientX - b.left, v.clientY - b.top)); if (!z || !(z in at)) return; if (turn++ % 2) to = String(z); else from = String(z); show(); };
    show(); return I;
  };

  // ---------- words that quote results ----------
  const hh = A[F].ten.areas[116], fd = A[F].ten.areas[87];
  $('l-title').textContent = `Why one place adds ${n(hh.net)} rides and another ${n(fd.net)}`;
  $('l-text').innerHTML = `<p>Ten cars in Hamilton Heights make ${n(hh.own)} trips and add ${n(hh.net)} rides. In the northern Financial District they make only ${n(fd.own)} trips but add ${n(fd.net)}. The difference is how many of those riders another car would have picked up anyway.</p>
    <p>Then there is the evening. Each bar shows where eight runs in ten land. Moving ten cars to other kerbs in the same area, with nobody added, already shifts the count by about ${n(A[F].ten.luck.shuffle_sd)} rides either way. So the same place can add 5 one evening and 23 the next.</p>
    <p class="fine">Dots are averages over ${A[F].ten.evenings} evenings with ${n(F)} cars out.</p>`;
  const top = A[HI], mid = A[F], low = A[LO], pays = (a, v = .25) => { const t = a.taste.find(t => !t.both && t.picky === v).who; return [t.picky.pay, t.rest.pay]; };
  $('m-title').textContent = 'Moving ten drivers can pay, unless cars are very scarce';
  $('m-lead').textContent = `Nobody new is added here: one area loses ten drivers and another gains them. We picked the 100 best moves using ${M.known} evenings, then tried them on ${mid.g5.new.n} others. With ${n(F)} cars out they added ${n(mid.g5.new.mean, 1)} rides on average, after a ${n(mid.g5.drive)}-minute drive, and ${mid.ends.north} of the 100 start in Harlem or further north.`;

  const [p7, q7] = pays(mid), [p10, q10] = pays(top), [p5, q5] = pays(low), miss = v => mid.taste.find(t => !t.both && t.picky === v).missed[2];
  $('r-title').textContent = 'Refusing long trips can pay, when cars are scarce';
  $('r-text').textContent = `Say a quarter of drivers refuse. With ${n(F)} cars out, those drivers average $${n(p7)} over two hours and the others $${n(q7)}. With ${n(HI)} it flips to $${n(p10)} against $${n(q10)}. Riders lose either way: at ${n(F)}, about ${n(miss(.25))}% of those going 20 to 30 minutes get no car, and ${n(miss(.5))}% when half refuse. No public record shows a declined trip, so the shares are made up.`;
  const K = Object.keys(U.fleets).map(Number), R = K.map(k => U.fleets[k].rides), peak = K[R.indexOf(Math.max(...R))], left = k => n(100 - U.fit[k].served_share * 100, U.fit[k].served_share > .99 ? 1 : 0);
  $('s-title').textContent = `The split hurts most at about ${n(peak)} cars`;
  $('s-lead').textContent = `With very few cars out, every car is busy under either rule, so sharing them changes less. With many, a spare one is always close. In between, the split costs up to ${n(Math.max(...R))} rides an evening. We ran each size five times with fresh random draws on all 118 evenings.`;
  $('s-fit-title').textContent = 'So how many cars were really out?';
  $('s-fit').innerHTML = `<p>Nobody publishes it, and the clues disagree. People on record typically waited ${n(U.fit[LO].recorded_median)} seconds. The simulator matches that at ${n(U.fitted)} cars, but there it leaves ${left(U.fitted)}% of riders with nothing, and everyone on record got a trip.</p><p>At ${n(F)} cars ${left(F)}% go without and at ${n(HI)} it is ${left(HI)}%, but the wait is too short. The city’s own figure for how often drivers have a rider also points to about ${n(HI)}.</p><p>We cannot settle it from public records, so the main results are shown for more than one size.</p>`;

  redraw.push(gap, tale, pay, sure, shift);
  redraw.forEach(f => f()); refuse();
  LAB.lessons = { redraw: () => { redraw.forEach(f => f()); luck(); }, luck, toy };
  addEventListener('resize', () => { clearTimeout(gap.w); gap.w = setTimeout(LAB.lessons.redraw, 150); });
})();
