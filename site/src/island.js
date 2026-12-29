// Manhattan laid on its side: avenues run across the screen, uptown to the right.
// On narrow screens it stands up again and shows only the part south of 110th Street.
LAB.Island = class {
  constructor(canvas, opt = {}) {
    this.el = canvas; this.g = canvas.getContext('2d'); this.opt = opt;
    this.base = document.createElement('canvas');
    this.buf = LAB.world._.buffers();
    this.ro = new ResizeObserver(() => this.fit()); this.ro.observe(canvas);
    this.fit();
  }
  static A = 29 * Math.PI / 180;                       // the street grid's tilt from true north
  static turn(x, y) { const s = Math.sin(this.A), c = Math.cos(this.A); return [x * s + y * c, x * c - y * s]; }
  static ink(name) {                                   // resolves light-dark() for canvas use
    const p = this.probe ??= document.body.appendChild(Object.assign(document.createElement('i'), { hidden: true }));
    p.style.color = `var(--${name})`; return getComputedStyle(p).color;
  }
  fit() {
    const w = this.el.clientWidth, h = this.el.clientHeight, d = Math.min(2, devicePixelRatio || 1);
    if (!w || !h) return;
    this.w = w; this.h = h; this.d = d; this.up = h > w * (this.opt.stand ?? .9);
    this.el.width = w * d; this.el.height = h * d;
    const core = LAB.world.core;
    if (!this.box) {                                   // the 61 zones in the study set the frame
      const p = Object.values(LAB.world.zones).filter(z => z.eligible).flatMap(z => z.rings.flat()).map(q => LAB.Island.turn(...q));
      const lim = (k, f) => p.reduce((m, q) => f(m, q[k]), p[0][k]);
      this.box = [lim(0, Math.min), lim(0, Math.max), lim(1, Math.min), lim(1, Math.max)];
    }
    const [u0, u1, v0, v1] = this.box, whole = this.opt.inset, end = w < 1000 && !whole && !this.opt.all ? u0 + 12400 : u1, pad = whole ? Math.max(whole * Math.min(w, h), 40) : 12;
    const L = (this.up ? h : w) - 2 * pad, W = (this.up ? w : h) - 2 * pad;
    this.k = Math.min(L / (end - u0), W / (v1 - v0));
    this.u0 = u0; this.v0 = v0;
    this.pu = pad + (this.up ? 0 : Math.max(0, L - (end - u0) * this.k) / 2); this.pv = pad + Math.max(0, W - (v1 - v0) * this.k) * (this.up && !whole && !this.opt.all ? 1 : .5);
    this.paintBase(); this.opt.onfit?.(this); this.draw?.();
  }
  at(x, y) {
    const [u, v] = LAB.Island.turn(x, y), a = this.pu + (u - this.u0) * this.k, b = this.pv + (v - this.v0) * this.k;
    return this.up ? [b, this.h - a] : [a, b];
  }
  back(px, py) {                                       // screen to world metres
    const a = this.up ? this.h - py : px, b = this.up ? px : py;
    const u = (a - this.pu) / this.k + this.u0, v = (b - this.pv) / this.k + this.v0, s = Math.sin(LAB.Island.A), c = Math.cos(LAB.Island.A);
    return [u * s + v * c, u * c - v * s];
  }
  ring(g, rings) { for (const r of rings) { r.forEach(([x, y], i) => g[i ? 'lineTo' : 'moveTo'](...this.at(x, y))); g.closePath(); } }
  paintBase() {
    const b = this.base, core = LAB.world.core, d = this.d;
    b.width = this.el.width; b.height = this.el.height;
    const g = b.getContext('2d'); g.setTransform(d, 0, 0, d, 0, 0);
    g.fillStyle = LAB.Island.ink('paper'); g.fillRect(0, 0, this.w, this.h);
    g.fillStyle = LAB.Island.ink('land'); g.beginPath();
    for (const z of Object.values(LAB.world.zones)) this.ring(g, z.rings);
    g.fill(); g.strokeStyle = LAB.Island.ink('land'); g.lineWidth = 1; g.stroke();
    if (this.opt.tint) for (const [id, z] of Object.entries(LAB.world.zones)) {
      const a = this.opt.tint(id); if (!a) continue;
      g.globalAlpha = a; g.fillStyle = LAB.Island.ink('ink'); g.beginPath(); this.ring(g, z.rings); g.fill(); g.globalAlpha = 1;
    }
    g.strokeStyle = LAB.Island.ink('street'); g.lineWidth = this.opt.street ?? Math.max(.6, 11 * this.k); g.lineJoin = 'round'; g.beginPath();
    const P = core.linePts, S = core.lineStart;
    for (let l = 0; l < S.length - 1; l++) for (let i = S[l]; i < S[l + 1]; i++) {
      const [x, y] = this.at(P[2 * i] / 2, P[2 * i + 1] / 2); i === S[l] ? g.moveTo(x, y) : g.lineTo(x, y);
    }
    g.stroke();
  }
  start() { const g = this.g; g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.globalCompositeOperation = 'source-over'; g.drawImage(this.base, 0, 0); g.setTransform(this.d, 0, 0, this.d, 0, 0); return g; }

  // Every car at time t. Two apps print in two inks that mix to black; one pool prints in black.
  cars(world, t, inks, alpha = 1) {
    const g = this.g, { CAR, SEG } = LAB.world._, b = LAB.world._.sample(world, t, 30, this.buf);
    if (inks.length > 1) this.tag(b);
    const r = this.r = Math.max(1.15, Math.min(2.6, 34 * this.k));
    g.globalCompositeOperation = LAB.dark() ? 'screen' : 'multiply';
    for (const app of inks.length > 1 ? [0, 1] : [-1]) {
      const move = new Path2D(), idle = new Path2D(), tail = new Path2D();
      for (let i = 0; i < b.nCars; i++) {
        const c = i * CAR; if (app >= 0 && b.cars[c + 5] !== app) continue;
        const [x, y] = this.at(b.cars[c], b.cars[c + 1]);
        if (b.cars[c + 3] === 1) idle.rect(x - r * .7, y - r * .7, r * 1.4, r * 1.4);
        else { move.moveTo(x + r, y); move.arc(x, y, r, 0, 7); }
      }
      for (let i = 0; i < b.nSegs; i++) { const s = i * SEG; if (app >= 0 && b.segApp[i] !== app) continue; tail.moveTo(...this.at(b.segs[s], b.segs[s + 1])); tail.lineTo(...this.at(b.segs[s + 2], b.segs[s + 3])); }
      g.fillStyle = g.strokeStyle = inks[Math.max(0, app)]; g.lineWidth = r * .8;
      g.globalAlpha = alpha * .28; g.stroke(tail); g.globalAlpha = alpha * .5; g.fill(idle); g.globalAlpha = alpha; g.fill(move);
    }
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
  }
  tag(b) {                                             // trails follow their cars in order: match each to its car's app
    const { CAR, SEG } = LAB.world._; b.segApp = b.segApp?.length >= b.nSegs ? b.segApp : new Uint8Array(b.nSegs * 2);
    let c = -1; for (let i = 0; i < b.nSegs; i++) {
      const s = i * SEG; if (b.segs[s + 4] === 1) { do c++; while (c < b.nCars && (b.cars[c * CAR] !== b.segs[s] || b.cars[c * CAR + 1] !== b.segs[s + 1])); }
      b.segApp[i] = b.cars[c * CAR + 5];
    }
  }
  marks(ids, solid, r, colour) {                       // solid: got a ride. ring: did not.
    const g = this.g, p = new Path2D();
    for (const i of ids) { const [x, y] = this.at(...LAB.world.riderXY(i)); p.moveTo(x + r, y); p.arc(x, y, r, 0, 7); }
    if (solid) { g.fillStyle = colour; g.fill(p); } else { g.strokeStyle = colour; g.lineWidth = Math.max(1, r * .42); g.stroke(p); }
  }
};
LAB.dark = () => { const t = document.documentElement.dataset.theme; return t ? t === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches; };
