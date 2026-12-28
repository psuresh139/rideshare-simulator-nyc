// The saved evening, decoded: streets, riders, cars and every world's dispatch log. No drawing here.
(() => {
  const NONE = 65535, PATIENCE = 600, AWAY = 3600;
  const FADE = 24;                 // seconds a car leaving Manhattan takes to fade after pickup
  const MAXV = 6000;               // vertices in the longest route (checked by tools/check_world.js)
  let core, N, nr;                 // data pack, node count, riders
  let cum;                         // metres along its line at every line vertex
  let rxy, dxy;                    // rider and destination points
  const zones = {}, zoneList = [], worlds = new Map();
  let index;

  // ---------- streets ----------
  const pt = [0, 0, 0];            // x, y, heading of the last point asked for
  function pointAt(arc, frac) {    // frac 0..1 of the travelled arc
    const l = core.arcLine[arc], a = core.lineStart[l], b = core.lineStart[l + 1] - 1, fwd = core.arcDir[arc] > 0;
    const d = (fwd ? frac : 1 - frac) * cum[b], P = core.linePts;
    let i = a;
    while (i < b - 1 && cum[i + 1] < d) i++;
    const s = cum[i + 1] - cum[i], k = s > 0 ? Math.min(1, Math.max(0, (d - cum[i]) / s)) : 0;
    const x0 = P[2 * i], y0 = P[2 * i + 1], dx = P[2 * i + 2] - x0, dy = P[2 * i + 3] - y0;
    pt[0] = (x0 + dx * k) / 2; pt[1] = (y0 + dy * k) / 2;
    pt[2] = fwd ? Math.atan2(dy, dx) : Math.atan2(-dy, -dx);
    return pt;
  }

  // Routes go to a scratch buffer as x, y, travelled cost (metres at the reference speed).
  const scratch = new Float32Array(MAXV * 3);
  let sn = 0;
  const put = (x, y, c) => {
    if (sn && scratch[3 * sn - 3] === x && scratch[3 * sn - 2] === y) { scratch[3 * sn - 1] = c; return; }
    scratch[3 * sn] = x; scratch[3 * sn + 1] = y; scratch[3 * sn + 2] = c; sn++;
  };
  function piece(arc, f0, f1, c0) {   // appends arc from f0 to f1, returns cost at its end
    const l = core.arcLine[arc], a = core.lineStart[l], b = core.lineStart[l + 1] - 1, fwd = core.arcDir[arc] > 0;
    const L = cum[b], w = core.arcLen[arc], P = core.linePts;
    if (f0 > 0) { pointAt(arc, f0); put(pt[0], pt[1], c0); }
    for (let k = 0; k <= b - a; k++) {
      const i = fwd ? a + k : b - k, f = L > 0 ? (fwd ? cum[i] : L - cum[i]) / L : 0;
      if (f < f0 || (f0 > 0 && f === f0)) continue;
      if (f > f1) break;
      put(P[2 * i] / 2, P[2 * i + 1] / 2, c0 + (f - f0) * w);
    }
    if (f1 < 1) { pointAt(arc, f1); put(pt[0], pt[1], c0 + (f1 - f0) * w); }
    return c0 + (f1 - f0) * w;
  }
  function trace(a, fa, b, fb) {      // fills scratch, returns total cost
    sn = 0; fa /= NONE; fb /= NONE;
    if (a === b && fa <= fb) return piece(a, fa, fb, 0);
    const { hop, arcU, arcV, outStart, outArc } = core;
    let c = piece(a, fa, 1, 0), x = arcV[a];
    const y = arcU[b];
    for (let k = 0; x !== y; k++) {
      if (k > 3000) throw new Error('Route does not end');
      const q = x * N + y, h = q & 1 ? hop[q >> 1] >> 4 : hop[q >> 1] & 15, e = outArc[outStart[x] + h];
      c = piece(e, 0, 1, c); x = arcV[e];
    }
    return piece(b, 0, fb, c);
  }
  function route(a, fa, b, fb) {
    trace(a, fa, b, fb);
    const one = sn === 1, out = new Float32Array(one ? 4 : 2 * sn);
    for (let i = 0; i < sn; i++) { out[2 * i] = scratch[3 * i]; out[2 * i + 1] = scratch[3 * i + 1]; }
    if (one) { out[2] = out[0]; out[3] = out[1]; }
    return out;
  }

  // Route cache: two halves of one arena. When a half fills, the older half is overwritten.
  const HALF = 3 << 20, arena = new Float32Array(2 * HALF);
  let gen = 1, at = 0;
  const legs = n => ({ off: new Uint32Array(n), n: new Uint16Array(n), gen: new Uint32Array(n) });
  let tripLegs;                       // the drive with a passenger is the same in every world
  function store(L, i) {
    if (at + 3 * sn > HALF) { gen++; at = 0; }
    const off = (gen & 1) * HALF + at;
    for (let k = 0; k < 3 * sn; k++) arena[off + k] = scratch[k];
    L.off[i] = off; L.n[i] = sn; L.gen[i] = gen; at += 3 * sn;
  }
  function tripLeg(i) {
    if (tripLegs.gen[i] + 1 < gen || !tripLegs.gen[i]) {
      trace(core.riderArc[i], core.riderFrac[i], core.destArc[i], core.destFrac[i]);
      store(tripLegs, i);
    }
    return tripLegs;
  }
  function pickLeg(w, i, k) {         // k is the position in the car's trip list
    const L = w._pick ??= legs(nr);
    if (L.gen[i] + 1 < gen || !L.gen[i]) {
      const c = w.logCar[i], p = k > w._tripAt[c] ? w._trips[k - 1] : -1;
      if (p < 0) trace(w.carArc[c], w.carFrac[c], core.riderArc[i], core.riderFrac[i]);
      else trace(core.destArc[p], core.destFrac[p], core.riderArc[i], core.riderFrac[i]);
      store(L, i);
    }
    return L;
  }

  // ---------- worlds ----------
  const join = (T, a, b) => { const o = new T(a.length + b.length); o.set(a); o.set(b, a.length); return o; };
  const upTo = (a, t) => { let lo = 0, hi = a.length; while (lo < hi) { const m = lo + hi >> 1; if (a[m] <= t) lo = m + 1; else hi = m; } return lo; };

  function build(name, patch) {
    const w = { name, info: patch ? patch.meta : index.split, logCar: core.logCar, logT: core.logT, logEta: core.logEta };
    for (const k of ['carArc', 'carFrac', 'carZone', 'carFree', 'carApp', 'carBoth'])
      w[k] = patch && patch[k] ? join(core[k].constructor, core[k], patch[k]) : core[k];
    if (patch) {
      w.logCar = core.logCar.slice(); w.logT = core.logT.slice(); w.logEta = core.logEta.slice();
      for (let k = 0, i = 0; k < patch.rider.length; k++) {
        i += patch.rider[k];
        w.logCar[i] = patch.car[k]; w.logT[i] = patch.t[k]; w.logEta[i] = patch.eta[k];
      }
    }
    const nc = w.nCars = w.carArc.length, start = w._tripAt = new Uint32Array(nc + 1);
    let served = 0;
    for (let i = 0; i < nr; i++) if (w.logCar[i] !== NONE) { start[w.logCar[i] + 1]++; served++; }
    for (let c = 0; c < nc; c++) start[c + 1] += start[c];
    const trips = w._trips = new Uint32Array(served), fill = start.slice();
    for (let i = 0; i < nr; i++) if (w.logCar[i] !== NONE) trips[fill[w.logCar[i]]++] = i;
    // Rider ids follow request time, dispatch order can differ. Lists are short: insertion sort.
    for (let c = 0; c < nc; c++) for (let k = start[c] + 1; k < start[c + 1]; k++) {
      const i = trips[k]; let j = k;
      while (j > start[c] && w.logT[trips[j - 1]] > w.logT[i]) { trips[j] = trips[j - 1]; j--; }
      trips[j] = i;
    }
    w._cur = new Int32Array(nc).fill(-1);   // each car's latest dispatch, remembered between frames
    w._curT = -1;
    w._pick = null;                         // route cache, made when the world is first drawn

    // Sorted event times make every count a binary search.
    const disp = new Uint32Array(served), pick = new Uint32Array(served), end = new Uint32Array(served), back = [];
    const req = [], got = [], miss = [];
    w._end = new Uint32Array(nr);           // when a rider's wait ends: pickup, or ten minutes after asking
    let n = 0;
    for (let i = 0; i < nr; i++) {
      const T = core.riderT[i], ok = w.logCar[i] !== NONE, p = ok ? w.logT[i] + w.logEta[i] : T + PATIENCE;
      w._end[i] = p;
      if (core.scored[i]) { req.push(T); (ok ? got : miss).push(p); }
      if (!ok) continue;
      const dz = core.destZone[i];
      disp[n] = w.logT[i]; pick[n] = p; end[n++] = dz > 0 ? p + core.tripSec[i] : p + FADE;
      if (dz) back.push(p + core.tripSec[i] + (dz < 0 ? AWAY : 0));
    }
    const S = a => Uint32Array.from(a).sort();
    w._ev = { req: S(req), got: S(got), miss: S(miss), disp: disp.sort(), pick: pick.sort(), end: end.sort(), back: S(back), free: S(w.carFree) };

    const t0 = LAB.T_START ?? 3600, step = 10, m = ((LAB.T_END ?? 11400) - t0) / step + 1;
    const s = w.series = { t0, step, waiting: new Uint16Array(m), missed: new Uint16Array(m), served: new Uint16Array(m) };
    for (let k = 0; k < m; k++) {
      const t = t0 + k * step;
      s.missed[k] = upTo(w._ev.miss, t); s.served[k] = upTo(w._ev.got, t);
      s.waiting[k] = upTo(w._ev.req, t) - s.missed[k] - s.served[k];
    }
    return w;
  }

  // Index of the car's latest dispatch at or before t, or start - 1.
  function current(w, c, t) {
    const T = w._trips, a = w._tripAt[c], b = w._tripAt[c + 1];
    let k = w._cur[c];
    if (k < a - 1 || k >= b || w._cur[c] === -1) k = a - 1;
    if (k >= a && w.logT[T[k]] > t) k = a - 1;
    while (k + 1 < b && w.logT[T[k + 1]] <= t) k++;
    return w._cur[c] = k;
  }

  // One car, written to reused fields: the renderer calls this for every car on every frame.
  const ABSENT = 0, IDLE = 1, PICKUP = 2, TRIP = 3;
  const q = { x: 0, y: 0, h: 0, state: 0, rider: -1, alpha: 1, L: null, i: 0, dist: 0, v: 0 };
  function look(w, c, t) {
    q.L = null; q.alpha = 1; q.rider = -1; q.state = ABSENT;
    const k = current(w, c, t);
    if (k < w._tripAt[c]) {
      if (t < w.carFree[c]) return q;
      q.state = IDLE; pointAt(w.carArc[c], w.carFrac[c] / NONE);
      q.x = pt[0]; q.y = pt[1]; q.h = pt[2];
      return q;
    }
    const i = w._trips[k], T = w.logT[i], P = T + w.logEta[i], dz = core.destZone[i], D = core.tripSec[i];
    if (t < P) { q.state = PICKUP; q.rider = i; along(pickLeg(w, i, k), i, (t - T) / (P - T), P - T); return q; }
    if (dz > 0 && t < P + D) { q.state = TRIP; q.rider = i; along(tripLeg(i), i, (t - P) / D, D); return q; }
    if (dz <= 0 && t < P + FADE) {
      q.state = TRIP; q.rider = i; q.alpha = 1 - (t - P) / FADE;
      pointAt(core.riderArc[i], core.riderFrac[i] / NONE);
    } else {
      if (!dz || t < P + D + (dz < 0 ? AWAY : 0)) return q;
      q.state = IDLE; pointAt(core.destArc[i], core.destFrac[i] / NONE);
    }
    q.x = pt[0]; q.y = pt[1]; q.h = pt[2];
    return q;
  }
  function along(L, i, f, sec) {
    const o = L.off[i], n = L.n[i], total = arena[o + 3 * n - 1], d = f * total;
    let lo = 0, hi = n - 1;
    while (hi - lo > 1) { const m = lo + hi >> 1; if (arena[o + 3 * m + 2] <= d) lo = m; else hi = m; }
    const a = o + 3 * lo, b = n > 1 ? a + 3 : a, s = arena[b + 2] - arena[a + 2], k = s > 0 ? Math.min(1, (d - arena[a + 2]) / s) : 0;
    const dx = arena[b] - arena[a], dy = arena[b + 1] - arena[a + 1];
    q.x = arena[a] + dx * k; q.y = arena[a + 1] + dy * k; q.h = Math.atan2(dy, dx);
    q.L = L; q.i = lo; q.off = o; q.dist = d; q.v = total / sec;
  }

  // Fills cars [x, y, heading, state, alpha, app, focus] and trails [x0, y0, x1, y1, fade0, fade1, state, focus].
  const CAR = 7, SEG = 8;
  const buffers = () => ({ cars: new Float32Array(12000 * CAR), nCars: 0, segs: new Float32Array(40000 * SEG), nSegs: 0 });
  function sample(w, t, tail, out, bright) {
    const A = out.cars; let S = out.segs, n = 0, m = 0;
    for (let c = 0; c < w.nCars; c++) {
      look(w, c, t);
      if (!q.state) continue;
      const f = bright ? bright[c] : 0, j = n++ * CAR;
      A[j] = q.x; A[j + 1] = q.y; A[j + 2] = q.h; A[j + 3] = q.state; A[j + 4] = q.alpha; A[j + 5] = w.carApp[c]; A[j + 6] = f;
      if (!q.L || !tail) continue;
      const len = Math.min(tail * q.v, q.dist);
      if (len < 1) continue;
      let x = q.x, y = q.y, d = q.dist, p = q.off + 3 * q.i;
      const stop = q.dist - len, full = tail * q.v;
      if ((m + 200) * SEG > S.length) { const g = new Float32Array(S.length * 2); g.set(S); out.segs = S = g; }
      for (let guard = 0; d > stop + .01 && guard < 200; guard++) {
        let x1 = arena[p], y1 = arena[p + 1], d1 = arena[p + 2];
        if (d1 < stop) { const k = (d - stop) / (d - d1); x1 = x + (x1 - x) * k; y1 = y + (y1 - y) * k; d1 = stop; }
        if (d - d1 > .01) {
          const s = m++ * SEG;
          S[s] = x; S[s + 1] = y; S[s + 2] = x1; S[s + 3] = y1;
          S[s + 4] = 1 - (q.dist - d) / full; S[s + 5] = 1 - (q.dist - d1) / full; S[s + 6] = q.state; S[s + 7] = f;
        }
        x = x1; y = y1; d = d1; p -= 3;
        if (p < q.off) break;
      }
    }
    out.nCars = n; out.nSegs = m;
    return out;
  }

  // ---------- public ----------
  const inside = (ring, x, y) => {
    let odd = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, ay] = ring[i], [bx, by] = ring[j];
      if (ay > y !== by > y && x < (bx - ax) * (y - ay) / (by - ay) + ax) odd = !odd;
    }
    return odd;
  };
  const NAMES = ['absent', 'idle', 'pickup', 'trip'];
  let starting;

  LAB.world = {
    zones, core: null,
    init: () => starting ??= (async () => {
      const [c, ix] = await Promise.all([LAB.data.load('core'), LAB.data.load('worlds-index')]);
      core = LAB.world.core = c; index = LAB.world.index = ix.meta.worlds;
      N = c.nodeXY.length / 2; nr = c.riderT.length;
      const P = c.linePts, n = c.lineStart.length - 1;
      cum = new Float32Array(P.length / 2);
      for (let l = 0; l < n; l++) for (let i = c.lineStart[l] + 1; i < c.lineStart[l + 1]; i++)
        cum[i] = cum[i - 1] + Math.hypot(P[2 * i] - P[2 * i - 2], P[2 * i + 1] - P[2 * i - 1]) / 2;
      rxy = new Float32Array(2 * nr); dxy = new Float32Array(2 * nr);
      for (let i = 0; i < nr; i++) {
        pointAt(c.riderArc[i], c.riderFrac[i] / NONE); rxy[2 * i] = pt[0]; rxy[2 * i + 1] = pt[1];
        pointAt(c.destArc[i], c.destFrac[i] / NONE); dxy[2 * i] = pt[0]; dxy[2 * i + 1] = pt[1];
      }
      tripLegs = legs(nr);
      for (const [id, z] of Object.entries(c.meta.zones)) {
        let area = 0, cx = 0, cy = 0, most = 0; const box = [1e9, 1e9, -1e9, -1e9];
        for (const r of z.rings) {
          let A = 0, X = 0, Y = 0;
          for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
            const k = r[j][0] * r[i][1] - r[i][0] * r[j][1];
            A += k; X += (r[j][0] + r[i][0]) * k; Y += (r[j][1] + r[i][1]) * k;
            box[0] = Math.min(box[0], r[i][0]); box[1] = Math.min(box[1], r[i][1]);
            box[2] = Math.max(box[2], r[i][0]); box[3] = Math.max(box[3], r[i][1]);
          }
          area += Math.abs(A / 2);
          if (Math.abs(A) > most) { most = Math.abs(A); cx = X / (3 * A); cy = Y / (3 * A); }
        }
        zones[id] = { name: z.name, eligible: z.eligible, rings: z.rings, center: [cx, cy], area, box };
        zoneList.push([+id, zones[id]]);
      }
      worlds.set('split', Promise.resolve(build('split', null)));
    })(),
    get(name) {
      if (!worlds.has(name)) {
        const p = LAB.world.init().then(() => name === 'split' ? worlds.get('split') : LAB.data.load('worlds/' + name).then(d => build(name, d)));
        worlds.set(name, p);
        if (worlds.size > 14) worlds.delete([...worlds.keys()].find(k => k.startsWith('plus10') && k !== name));   // cheap to rebuild
        p.catch(() => worlds.delete(name));
      }
      return worlds.get(name);
    },
    riderXY: i => [rxy[2 * i], rxy[2 * i + 1]],
    destXY: i => core.destZone[i] > 0 ? [dxy[2 * i], dxy[2 * i + 1]] : null,
    rider(w, i, t) {
      const T = core.riderT[i], ok = w.logCar[i] !== NONE, end = w._end[i], D = w.logT[i];
      const status = t < T ? 'before' : !ok ? (t < end ? 'waiting' : 'missed')
        : t < D ? 'waiting' : t < end ? 'assigned' : t < end + core.tripSec[i] ? 'riding' : 'done';
      return { status, car: ok ? w.logCar[i] : null, dispatchT: ok ? D : null, pickupT: ok ? end : null, wait: Math.max(0, Math.min(t, end) - T) };
    },
    car(w, c, t) {
      look(w, c, t);
      const no = !q.state;
      return { x: no ? null : q.x, y: no ? null : q.y, heading: no ? 0 : q.h, state: NAMES[q.state], rider: q.rider < 0 ? null : q.rider, alpha: q.alpha };
    },
    // Riders are the scored ones: waiting means asked, not yet picked up, not yet given up.
    counts(w, t) {
      const e = w._ev, missed = upTo(e.miss, t), served = upTo(e.got, t), disp = upTo(e.disp, t), pick = upTo(e.pick, t);
      return { waiting: upTo(e.req, t) - missed - served, missed, served, idle: upTo(e.free, t) + upTo(e.back, t) - disp, pickup: disp - pick, trip: pick - upTo(e.end, t) };
    },
    route,
    zoneAt(x, y) {
      for (const [id, z] of zoneList)
        if (x >= z.box[0] && x <= z.box[2] && y >= z.box[1] && y <= z.box[3] && z.rings.some(r => inside(r, x, y))) return id;
      return null;
    },
    diff(a, b) {
      const gained = [], lost = [];
      for (let i = 0; i < nr; i++) if (core.scored[i]) {
        const p = a.logCar[i] !== NONE, r = b.logCar[i] !== NONE;
        if (r && !p) gained.push(i); else if (p && !r) lost.push(i);
      }
      return { gained: Uint32Array.from(gained), lost: Uint32Array.from(lost) };
    },
    // For the renderer and the checks.
    _: { CAR, SEG, buffers, sample, trace, pointAt: (a, f) => pointAt(a, f).slice(), size: () => sn, xy: () => rxy, FADE, NONE },
  };
})();
