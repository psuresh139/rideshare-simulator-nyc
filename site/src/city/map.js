// The city: camera, streets, buildings, cars and riders in WebGL2. Draws only when something changes.
(() => {
  const FIELD = .36;                      // tangent of half the field of view across the shorter side
  const RAD = Math.PI / 180, NORTH = 29;  // Manhattan's avenues run 29 degrees east of north
  const PARKS = new Set([43, 120, 128]);
  const clamp = (x, a, b) => x < a ? a : x > b ? b : x, mix = (a, b, k) => a + (b - a) * k;
  const smooth = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
  const store = LAB.store.state;
  let canvas, gl, W = 1, H = 1, ratio = 1, quality = 1, small = false, lost = false;

  // ---------- camera: a ground point, distance to it, pitch from straight down, compass bearing ----------
  const cam = { x: 0, y: 0, dist: 20000, pitch: 45, bearing: NORTH };
  const inset = { left: 0, right: 0, top: 0, bottom: 0 }, shift = [0, 0];   // projected centre, in px from the middle
  const M = lens(), F = lens();           // M is what is on screen, F is for fitting
  function lens() { return { ex: 0, ey: 0, ez: 0, rx: 0, ry: 0, ux: 0, uy: 0, uz: 0, nx: 0, ny: 0, nz: 0, f: 1, cx: 0, cy: 0 }; }
  function aim(m, c, sx, sy) {
    const p = c.pitch * RAD, b = c.bearing * RAD, sp = Math.sin(p), cp = Math.cos(p), fx = Math.sin(b), fy = Math.cos(b);
    m.nx = -fx * sp; m.ny = -fy * sp; m.nz = cp;
    m.ex = c.x + m.nx * c.dist; m.ey = c.y + m.ny * c.dist; m.ez = cp * c.dist;
    m.rx = fy; m.ry = -fx; m.ux = fx * cp; m.uy = fy * cp; m.uz = sp;
    m.f = Math.min(H, W * 1.25) / (2 * FIELD); m.cx = W / 2 + sx; m.cy = H / 2 + sy;
    return m;
  }
  const P = [0, 0, 0];                    // px, py, depth of the last projected point
  function see(m, x, y, z) {
    const dx = x - m.ex, dy = y - m.ey, dz = z - m.ez, w = -(m.nx * dx + m.ny * dy + m.nz * dz), k = m.f / Math.max(w, 1e-3);
    P[0] = m.cx + (m.rx * dx + m.ry * dy) * k; P[1] = m.cy - (m.ux * dx + m.uy * dy + m.uz * dz) * k; P[2] = w;
    return w > 1;
  }
  const G = [0, 0];
  function ground(m, px, py, reach = 60000) {   // ground point under a pixel; the horizon is held at `reach`
    const a = (px - m.cx) / m.f, b = (m.cy - py) / m.f;
    const dx = m.rx * a + m.ux * b - m.nx, dy = m.ry * a + m.uy * b - m.ny, dz = m.uz * b - m.nz;
    const s = Math.min(dz < -1e-5 ? -m.ez / dz : 1e9, reach / Math.hypot(dx, dy, 1e-6));
    G[0] = m.ex + dx * s; G[1] = m.ey + dy * s;
    return G;
  }
  const reach = () => Math.max(cam.dist * 3, 600);
  // Pitch follows height: tilted over the city, close to straight down among people.
  const lean = d => mix(20, 50, smooth(Math.log(350), Math.log(9000), Math.log(d)));
  const settle = () => {
    cam.dist = clamp(cam.dist, 70, 70000); cam.pitch = clamp(cam.pitch, 0, 80);
    cam.x = clamp(cam.x, -8000, 8000); cam.y = clamp(cam.y, -15000, 13000);
    cam.bearing = ((cam.bearing + 180) % 360 + 360) % 360 - 180;
  };

  // ---------- named views ----------
  let outline = [], place = null;         // place is 'home' or 'harbor' while the camera rests there
  const centre = () => [(inset.left - inset.right) / 2, (inset.top - inset.bottom) / 2];
  function homeView() {
    const w = Math.max(120, W - inset.left - inset.right), h = Math.max(120, H - inset.top - inset.bottom), wide = smooth(.75, 1.5, w / h);
    const c = { x: 0, y: 0, dist: 26000, pitch: mix(26, 47, wide), bearing: mix(NORTH - 3, -36, wide) }, [sx, sy] = centre();
    const pad = Math.min(w, h) * .055;
    for (let k = 0; k < 24; k++) {
      aim(F, c, sx, sy);
      let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
      for (const [x, y] of outline) { see(F, x, y, 0); x0 = Math.min(x0, P[0]); x1 = Math.max(x1, P[0]); y0 = Math.min(y0, P[1]); y1 = Math.max(y1, P[1]); }
      const a = ground(F, F.cx, F.cy).slice(), b = ground(F, (x0 + x1) / 2, (y0 + y1) / 2);
      c.x += (b[0] - a[0]) * .8; c.y += (b[1] - a[1]) * .8;
      c.dist *= clamp(Math.max((x1 - x0) / (w - 2 * pad), (y1 - y0) / (h - 2 * pad)), .5, 2) ** .8;
    }
    return c;
  }
  const harborView = () => {
    const tall = smooth(1.2, .55, W / H);
    return { x: mix(-2750, -3150, tall), y: mix(-7200, -8000, tall), dist: mix(5600, 6500, tall), pitch: mix(76, 69, tall), bearing: mix(28, 29, tall) };
  };
  const goTo = (name, ms) => { const v = name === 'home' ? homeView() : harborView(); return flyTo(v, { ms, name }); };

  // ---------- flights: van Wijk and Nuij's smooth zoom and pan ----------
  let flight = null;
  function flyTo(to, { ms, name = null } = {}) {
    cancel();
    const a = { ...cam }, b = { ...cam };
    for (const k of Object.keys(cam)) if (Number.isFinite(to[k])) b[k] = to[k];
    b.dist = clamp(b.dist, 70, 70000);
    b.bearing = a.bearing + ((b.bearing - a.bearing + 180) % 360 + 360) % 360 - 180;
    if (ms === 0 || LAB.reduced()) {
      if (ms !== 0) canvas.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, easing: 'ease-out' });
      Object.assign(cam, b); settle(); place = name; draw();
      return Promise.resolve(true);
    }
    const rho = 1.3, d = Math.hypot(b.x - a.x, b.y - a.y), w0 = a.dist, w1 = b.dist, near = d < Math.min(w0, w1) * 1e-3;
    let S, r0 = 0;
    if (near) S = Math.abs(Math.log(w1 / w0)) / rho;
    else {
      const R = rho * rho, q0 = (w1 * w1 - w0 * w0 + R * R * d * d) / (2 * w0 * R * d), q1 = (w1 * w1 - w0 * w0 - R * R * d * d) / (2 * w1 * R * d);
      r0 = -Math.asinh(q0); S = (-Math.asinh(q1) - r0) / rho;
    }
    ms ??= clamp(500 + S * 700, 600, 3600);
    return new Promise(done => { flight = { a, b, d, w0, w1, near, r0, S, rho, ms, start: 0, name, done }; draw(); });
  }
  function fly(now) {
    const f = flight;
    f.start ||= now;
    const u = clamp((now - f.start) / f.ms, 0, 1), k = u * u * u * (u * (6 * u - 15) + 10), s = k * f.S;
    let g = k, w;
    if (f.near) w = f.w0 * Math.exp((f.w1 < f.w0 ? -1 : 1) * f.rho * s);
    else {
      w = f.w0 * Math.cosh(f.r0) / Math.cosh(f.rho * s + f.r0);
      g = f.w0 * (Math.cosh(f.r0) * Math.tanh(f.rho * s + f.r0) - Math.sinh(f.r0)) / (f.rho * f.rho * f.d);
    }
    cam.dist = w; cam.x = mix(f.a.x, f.b.x, g); cam.y = mix(f.a.y, f.b.y, g);
    cam.pitch = mix(f.a.pitch, f.b.pitch, k); cam.bearing = mix(f.a.bearing, f.b.bearing, k);
    if (u === 1) { Object.assign(cam, f.b); settle(); flight = null; place = f.name; f.done(true); }
  }
  function cancel() {
    vx = vy = vb = vp = 0; zoomLeft = 0; place = null;
    if (flight) { const f = flight; flight = null; f.done(false); }
  }

  // ---------- hands ----------
  let vx = 0, vy = 0, vb = 0, vp = 0;     // glide after a throw, in metres and degrees a second
  let zoomLeft = 0, zx = 0, zy = 0;       // zoom still owed to the wheel, and the pixel it is centred on
  function pan(x0, y0, x1, y1) {
    aim(M, cam, shift[0], shift[1]);
    const a = ground(M, x0, y0, reach()), ax = a[0], ay = a[1], b = ground(M, x1, y1, reach());
    cam.x += ax - b[0]; cam.y += ay - b[1];
    return [ax - b[0], ay - b[1]];
  }
  function zoom(k, px, py) {              // multiplies distance by k, holding the ground under the pixel
    aim(M, cam, shift[0], shift[1]);
    const a = ground(M, px, py, reach()), ax = a[0], ay = a[1], d = cam.dist;
    cam.dist = clamp(d * k, 70, 70000);
    cam.pitch = clamp(cam.pitch + lean(cam.dist) - lean(d), 0, 80);
    aim(M, cam, shift[0], shift[1]);
    const b = ground(M, px, py, reach()), max = d * .6;
    cam.x += clamp(ax - b[0], -max, max); cam.y += clamp(ay - b[1], -max, max);
    settle();
  }
  function turn(db, dp) { cam.bearing += db; cam.pitch = clamp(cam.pitch + dp, 0, 80); settle(); }
  const taps = new Set();
  function hands() {
    const on = new Map();
    let moved = 0, spin = false, last = 0, mode = '', x0 = 0, y0 = 0;
    const at = e => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
    canvas.addEventListener('contextmenu', e => e.preventDefault());
    canvas.addEventListener('pointerdown', e => {
      canvas.setPointerCapture(e.pointerId);
      const glide = flight || Math.hypot(vx, vy) > cam.dist * .05;
      cancel();
      on.set(e.pointerId, at(e));
      if (on.size === 1) { moved = glide ? 99 : 0; [x0, y0] = at(e); spin = e.button === 2 || e.shiftKey || e.ctrlKey; } else { moved = 99; mode = ''; }
      last = e.timeStamp; draw();
    });
    canvas.addEventListener('pointermove', e => {
      const p = on.get(e.pointerId), q = at(e);
      if (!p) { if (e.pointerType === 'mouse' && !store.playing) hover(q); return; }
      const dx = q[0] - p[0], dy = q[1] - p[1], dt = Math.max(1, e.timeStamp - last) / 1000;
      if (on.size === 1) {
        if (moved < 5 && Math.hypot(q[0] - x0, q[1] - y0) < 5) return;
        moved = 99; canvas.style.cursor = 'grabbing';
        if (spin) turn(dx * .28, -dy * .22);
        else {
          const [mx, my] = pan(p[0], p[1], q[0], q[1]), k = Math.min(1, dt * 18);
          vx = mix(vx, mx / dt, k); vy = mix(vy, my / dt, k);
        }
        last = e.timeStamp;
      } else if (on.size === 2) {
        const o = [...on].find(([id]) => id !== e.pointerId)[1];
        const ax = p[0] - o[0], ay = p[1] - o[1], bx = q[0] - o[0], by = q[1] - o[1], A = Math.hypot(ax, ay), B = Math.hypot(bx, by);
        // Two fingers side by side moving up or down together tilt; anything else pinches, turns and pans.
        if (!mode) { if (Math.hypot(dx, dy) < 3) return; mode = Math.abs(ax) > 1.6 * Math.abs(ay) && Math.abs(dy) > 2 * Math.abs(dx) ? 'tilt' : 'pinch'; }
        if (mode === 'tilt') turn(0, -dy * .16);
        else if (A > 10 && B > 10) {
          let r = (Math.atan2(by, bx) - Math.atan2(ay, ax)) / RAD; r = (r + 540) % 360 - 180;
          const mx = (q[0] + o[0]) / 2, my = (q[1] + o[1]) / 2;
          pan((p[0] + o[0]) / 2, (p[1] + o[1]) / 2, mx, my);
          zoom(A / B, mx, my); cam.bearing -= r;
        }
      }
      on.set(e.pointerId, q); settle(); draw();
    });
    const up = e => {
      if (!on.delete(e.pointerId)) return;
      canvas.style.cursor = '';
      if (e.timeStamp - last > 70 || on.size || spin || LAB.reduced()) vx = vy = 0;
      const v = Math.hypot(vx, vy), max = cam.dist * 5;
      if (v > max) { vx *= max / v; vy *= max / v; }
      if (e.type === 'pointerup' && !on.size && moved < 5 && e.button !== 2) tap(...at(e), e);
      draw();
    };
    canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('wheel', e => {
      e.preventDefault();
      const d = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 400 : 1), z = zoomLeft;
      cancel();
      [zx, zy] = at(e);
      zoomLeft = clamp(z + clamp(d, -240, 240) * (e.ctrlKey ? .01 : .0022), -1.6, 1.6);
      if (LAB.reduced()) { zoom(Math.exp(zoomLeft), zx, zy); zoomLeft = 0; }
      draw();
    }, { passive: false });
    canvas.addEventListener('keydown', e => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      const X = { ArrowLeft: -1, ArrowRight: 1 }[e.key] || 0, Y = { ArrowUp: 1, ArrowDown: -1 }[e.key] || 0, Z = { '+': -1, '=': -1, '-': 1, _: 1 }[e.key] || 0;
      if (e.key === 'Enter') { e.preventDefault(); return tap(M.cx, M.cy, e); }
      if (!X && !Y && !Z) return;
      e.preventDefault();
      const z = zoomLeft, was = [vx, vy, vb, vp], still = LAB.reduced();
      cancel();
      if (Z) { zx = M.cx; zy = M.cy; zoomLeft = clamp(z + Z * .4, -1.6, 1.6); if (still) { zoom(Math.exp(zoomLeft), zx, zy); zoomLeft = 0; } }
      else if (e.shiftKey) { if (still) turn(X * 12, Y * 6); else { vb = clamp(was[2] + X * 60, -120, 120); vp = clamp(was[3] + Y * 32, -60, 60); } }
      else {
        const s = cam.dist * (still ? .14 : .62), b = cam.bearing * RAD, mx = (X * Math.cos(b) + Y * Math.sin(b)) * s, my = (Y * Math.cos(b) - X * Math.sin(b)) * s;
        if (still) { cam.x += mx; cam.y += my; settle(); } else { vx = was[0] * .5 + mx; vy = was[1] * .5 + my; }
      }
      draw();
    });
    let nextHover = null;
    function hover(q) {
      if (nextHover) { nextHover = q; return; }
      nextHover = q;
      setTimeout(() => { const h = !flight && !on.size && pick(...nextHover); nextHover = null; if (!on.size) canvas.style.cursor = h && h.kind !== 'zone' ? 'pointer' : ''; }, 60);
    }
  }
  function tap(x, y, e) { const hit = pick(x, y); for (const f of [...taps]) f(hit, e); }
  function glide(dt) {                    // true while still moving
    let busy = false;
    if (vx || vy || vb || vp) {
      cam.x += vx * dt; cam.y += vy * dt; turn(vb * dt, vp * dt);
      const k = Math.exp(-dt * 4.6); vx *= k; vy *= k; vb *= k; vp *= k;
      if (Math.hypot(vx, vy) < cam.dist * .004 && Math.abs(vb) + Math.abs(vp) < .5) vx = vy = vb = vp = 0; else busy = true;
    }
    if (zoomLeft) {
      const k = Math.abs(zoomLeft) < .002 ? zoomLeft : zoomLeft * (1 - Math.exp(-dt * 13));
      zoom(Math.exp(k), zx, zy); zoomLeft -= k; busy ||= !!zoomLeft;
    }
    return busy;
  }

  // ---------- shaders ----------
  const COLORS = ['bg', 'water', 'land', 'park', 'street', 'building', 'ink', 'ride', 'miss', 'car', 'idle'];
  const frame = new Float32Array(32 + 4 * COLORS.length);
  const HEAD = `#version 300 es
precision highp float; precision highp int;
layout(std140) uniform Frame {
  mat4 vp; vec4 eye; vec4 size; vec4 fog; vec4 mood;
  vec4 ${COLORS.map(c => 'c_' + c).join(', ')};
};
#define PXM eye.w
#define DPR size.z
#define DIM mood.x
#define DARK mood.y
`;
  const VERT = HEAD + `
float haze(vec3 p) { float e = max(0., distance(p, eye.xyz) - fog.x) / fog.y; return 1. - exp(-e * sqrt(e)); }
// A ground ribbon from a to b. Half width in metres, never thinner on screen than px, allowing for foreshortening.
vec3 ribbon(vec2 a, vec2 b, float half_, float px, float cap, out vec2 uv, out float hpx, out float thin) {
  int i = gl_VertexID; float end = float(i & 1), side = float(i >> 1) * 2. - 1.;
  vec2 d = b - a; float len = max(length(d), 1e-4); d /= len;
  vec2 n = vec2(-d.y, d.x), p = mix(a, b, end);
  float w = max((vp * vec4(p, 0., 1.)).w, 1.);
  vec3 to = normalize(vec3(p, 0.) - eye.xyz);
  float across = dot(n, normalize(to.xy + 1e-5)), scale = PXM / w * mix(1., max(-to.z, .12), across * across);
  hpx = max(half_ * scale, px); thin = clamp(half_ * scale / px, 0., 1.);
  float h = (hpx + .5) / scale;
  p += n * side * h + d * (end * 2. - 1.) * cap * h;
  uv = vec2(dot(p - a, d) / h, side); 
  return vec3(p, len / h);
}
`;
  const SHADERS = {
    ground: [`layout(location=0) in vec2 p; layout(location=1) in float kind; out vec2 q; flat out float k;
      void main() { q = p; k = kind; gl_Position = vp * vec4(p, 0., 1.); }`,
    `in vec2 q; flat in float k; out vec4 o; uniform vec4 tint;
      void main() {
        float d = distance(vec3(q, 0.), eye.xyz), e = max(0., d - fog.x) / fog.y, f = 1. - exp(-e * sqrt(e));
        vec3 c = k < .5 ? c_water.rgb : k < 1.5 ? c_land.rgb : c_park.rgb;
        if (k > .5) c = mix(c, mix(c_bg.rgb, c, .55), DIM);
        o = vec4(mix(c, c_bg.rgb, f), 1.);
        if (tint.a > 0.) o = vec4(tint.rgb * tint.a, tint.a) * (1. - f);
      }`],
    street: [`layout(location=0) in vec4 ab; layout(location=1) in float width; out vec3 uv; flat out float L, hp; out float al;
      void main() {
        vec2 s; float thin; float big = smoothstep(9., 17., width);
        vec3 r = ribbon(ab.xy, ab.zw, width * .5, .5 * DPR, 1., s, hp, thin);
        L = r.z; uv = vec3(s, 0.); vec3 p = vec3(r.xy, 0.);
        al = mix(mix(.30, .85, big), 1., thin * thin) * (1. - haze(p)) * mix(1., .55, DIM);
        gl_Position = vp * vec4(p, 1.);
      }`,
    `in vec3 uv; flat in float L, hp; in float al; out vec4 o;
      void main() {
        float x = max(max(-uv.x, uv.x - L), 0.), a = clamp((1. - length(vec2(x, uv.y))) * (hp + .5), 0., 1.) * al;
        o = vec4(c_street.rgb * a, a);
      }`],
    wall: [`layout(location=0) in vec4 ab; layout(location=1) in float height; layout(location=2) in vec2 more; out vec3 col; out float up; flat out float hz;
      void main() {
        vec2 a = ab.xy * .5, b = ab.zw * .5, p = (gl_VertexID & 1) == 0 ? a : b, n = normalize(vec2(b.y - a.y, a.x - b.x) + 1e-6);
        float top = float(gl_VertexID >> 1), h = height * .1 * smoothstep(0., 1., clamp(mood.z * 2. - more.x, 0., 1.));
        h = fog.z * (1. - exp(-h / fog.z));
        float lit = .5 + .5 * dot(n, normalize(vec2(-.86, -.5)));
        vec3 q = vec3(p, h * top);
        col = c_building.rgb * mix(mix(.83, .985, lit), mix(.62, 1.22, lit * lit), DARK) * mix(mix(.95, .72, DARK), 1., top) * (1. + (more.y - .5) * .07);
        col = mix(col, c_ink.rgb, DARK * .05 * smoothstep(60., 300., height * .1) * top);
        float f = haze(q); col = mix(mix(col, c_land.rgb, DIM * .62), c_bg.rgb, f);
        up = top; hz = 1. - f; gl_Position = vp * vec4(q, 1.);
      }`,
    `in vec3 col; in float up; flat in float hz; out vec4 o;
      void main() {
        float e = 1. - smoothstep(0., 1.6 * fwidth(up), 1. - up);
        o = vec4(col + (DARK > .5 ? c_building.rgb * .55 : vec3(.05)) * e * hz * (1. - DIM), 1.);
      }`],
    roof: [`layout(location=0) in vec2 p; layout(location=1) in float height; layout(location=2) in vec2 more; out vec3 col;
      void main() {
        float h = height * .1 * smoothstep(0., 1., clamp(mood.z * 2. - more.x, 0., 1.));
        h = fog.z * (1. - exp(-h / fog.z));
        vec3 q = vec3(p * .5, h);
        col = c_building.rgb * mix(1.03, 1.08, DARK) * (1. + (more.y - .5) * .09);
        col = mix(col, c_ink.rgb, DARK * .07 * smoothstep(40., 300., height * .1));
        col = mix(mix(col, c_land.rgb, DIM * .62), c_bg.rgb, haze(q));
        gl_Position = vp * vec4(q, 1.);
      }`, `in vec3 col; out vec4 o; void main() { o = vec4(col, 1.); }`],
    trail: [`layout(location=0) in vec4 ab; layout(location=1) in vec4 more; out vec2 uv; flat out float hp; out float al; flat out vec3 col; uniform float strength;
      void main() {
        float trip = step(2.5, more.z), thin; 
        vec3 r = ribbon(ab.xy, ab.zw, mix(1.1, 1.7, trip), mix(.45, .62, trip) * DPR, 0., uv, hp, thin);
        float k = (gl_VertexID & 1) == 0 ? more.x : more.y;
        vec3 p = vec3(r.xy, 1.);
        al = k * k * mix(.5, .85, trip) * mix(.55, 1., thin) * (1. - .92 * haze(p)) * strength * mix(1. - .9 * DIM, 1., more.w);
        col = mix(mix(c_idle.rgb, c_car.rgb, .35), mix(c_car.rgb, c_ride.rgb, .22), trip);
        gl_Position = vp * vec4(p, 1.);
      }`,
    `in vec2 uv; flat in float hp; in float al; flat in vec3 col; out vec4 o;
      void main() { float a = clamp((1. - abs(uv.y)) * (hp + .5), 0., 1.) * al; o = vec4(col * a, a * mix(1., .55, DARK)); }`],
    car: [`layout(location=0) in vec4 pos; layout(location=1) in vec3 more; out vec2 uv; flat out float r; flat out vec4 k; uniform float strength;
      void main() {
        vec3 p = vec3(pos.xy, 1.); vec4 c = vp * vec4(p, 1.);
        float s = pos.w, trip = step(2.5, s), pick = step(1.5, s) * (1. - trip);
        float want = 4.6 * PXM / max(c.w, 1.), least = (s < 1.5 ? .95 : trip > .5 ? 1.45 : 1.15) * DPR;
        r = min(max(want, least), 13. * DPR) * mix(1., 1.25, more.z);
        float a = more.x * (s < 1.5 ? .62 : trip > .5 ? 1. : .9) * mix(.5, 1., clamp(want / least, 0., 1.)) * (1. - .9 * haze(p)) * mix(1. - .88 * DIM, 1., more.z);
        k = vec4(s, more.y, a * strength, 0.);
        float pad = 1. + 2. / r + DARK * trip * 1.6;
        uv = (vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.) * pad;
        c.xy += uv * r / size.xy * 2. * c.w; gl_Position = a < .01 ? vec4(2., 2., 2., 1.) : c;
      }`,
    `in vec2 uv; flat in float r; flat in vec4 k; out vec4 o;
      void main() {
        float big = smoothstep(3., 5.5, r / DPR), round_ = length(uv), dia = (abs(uv.x) + abs(uv.y)) * .88;
        float d = mix(round_, dia, k.y * big), a = clamp((1. - d) * r + .5, 0., 1.);
        vec3 c = k.x < 1.5 ? c_idle.rgb : k.x < 2.5 ? mix(c_idle.rgb, c_car.rgb, .62) : c_car.rgb;
        float in_ = clamp((.62 - d) * r + .5, 0., 1.);                                 // hollow while empty
        if (k.x < 2.5) a *= 1. - big * in_ * .72; else c = mix(c, c_ride.rgb, big * clamp((.5 - round_) * r + .5, 0., 1.));
        float glow = k.x > 2.5 ? DARK * .16 * exp(-round_ * round_ * 1.1) * (1. - big) : 0.;
        a = max(a, 0.) * k.z; glow *= k.z * (1. - a);
        o = vec4(c * a + mix(c_car.rgb, c_ride.rgb, .5) * glow, a);
      }`],
    // Riders carry their own times, so the same buffer serves every moment. mode 0 recent, 1 missed, 2 outcomes, 3 in focus
    rider: [`layout(location=0) in vec2 pos; layout(location=1) in vec4 when; out vec2 uv; flat out float r, p, al; flat out int st; flat out float own;
      uniform int mode; uniform float strength, now;
      void main() {
        float req = when.x, end = when.y, disp = when.z; int flag = int(when.w); bool lost = (flag & 1) == 1, scored = (flag & 2) == 2;
        float age = now - end, grow = 1.; st = -1; p = 0.; al = 1.; own = 0.;
        if (mode == 2) { if (now >= end) { st = lost ? 2 : 1; grow = 1. + .9 * exp(-age / 25.); } }
        else if (now >= req && now < end && mode != 1) {
          st = 0; p = (now - req) / 600.; own = step(disp, now); grow = smoothstep(-6., 14., now - req); al = scored ? 1. : .42;
        } else if (now >= end && lost && mode != 0 && (scored || mode == 3)) {
          st = 2; grow = 1. + .7 * exp(-age / 30.); al = mode == 3 ? 1. : mix(1., .3, smoothstep(0., 1200., age));
        } else if (now >= end && !lost && mode != 1) {
          float f = age / 45.; if (f < 1.) { st = 1; grow = 1. + f * .8; al = (1. - f * f) * (scored ? 1. : .42); }
        }
        vec3 q = vec3(pos, 1.); vec4 c = vp * vec4(q, 1.);
        float want = (st == 2 && mode != 3 ? 4.6 : 5.4) * PXM / max(c.w, 1.), least = (mode == 2 ? min(2.7, max(1.5, size.x / DPR / 260.)) : mode == 3 ? 8. : st == 0 ? 1.35 : 1.75) * DPR;
        al *= strength * mix(.5, 1., clamp(want / least, 0., 1.)) * (1. - .85 * haze(q)) * (mode == 3 ? 1. : 1. - .85 * DIM);
        r = min(max(want, least), 20. * DPR) * grow;
        uv = (vec2(gl_VertexID & 1, gl_VertexID >> 1) * 2. - 1.) * (1. + 1.5 / max(r, 1.));
        c.xy += uv * r / size.xy * 2. * c.w; gl_Position = st < 0 || al < .01 ? vec4(2., 2., 2., 1.) : c;
      }`,
    `in vec2 uv; flat in float r, p, al, own; flat in int st; out vec4 o;
      float ball(vec2 c, float s) { return clamp((s - length(uv - c)) * r + .5, 0., 1.); }
      void main() {
        float d = length(uv), disc = ball(vec2(0.), 1.), big = smoothstep(3.2, 5.5, r / DPR), huge = smoothstep(9., 13., r / DPR);
        float ring = disc - ball(vec2(0.), .76), turn = fract(atan(uv.x, uv.y) / 6.2831853), inner = ball(vec2(0.), .66);
        float body = max(ball(vec2(0., .2), .2), min(ball(vec2(0., -.52), .42), inner)), dot_ = mix(ball(vec2(0.), .36), body, huge);
        vec3 c; float a;
        if (st == 0) {
          vec3 late = mix(c_ink.rgb, c_miss.rgb, smoothstep(.55, .95, p) * (1. - own));
          float arc = clamp((p - turn) * 6.28 * r + .5, 0., 1.);
          vec3 who = mix(late, c_ride.rgb, own * .85);
          float ra = ring * mix(.24, 1., arc);
          a = mix(disc * .8, max(ra, dot_), big); c = mix(who, dot_ > ra ? who : late, big);
          if (big > .01) { float bed = disc * big * .72 * (1. - a); o = vec4(c * a + c_land.rgb * bed, a + bed) * al; return; }
        } else if (st == 1) { a = disc; c = mix(c_ride.rgb, vec3(1.), body * huge); }
        else {
          float gap = clamp((abs(turn - .125) * 6.28 - .42) * r + .5, 0., 1.);           // broken ring: no ride
          a = mix(disc, max(ring * gap, dot_ * .9), big); c = c_miss.rgb;
          if (big > .01) { float bed = disc * big * .6 * (1. - a); o = vec4(c * a + c_land.rgb * bed, a + bed) * al; return; }
        }
        o = vec4(c * a, a) * al;
      }`],
    glow: [`layout(location=0) in vec4 ab; layout(location=1) in float v; out vec2 uv; flat out float L, al; uniform float strength, halo;
      void main() {
        float hp, thin; vec3 r = ribbon(ab.xy, ab.zw, mix(4., 7., v) * mix(1., 2.6, halo), mix(.7, 1.5, v) * mix(1., 3.2, halo) * DPR, 1., uv, hp, thin);
        L = r.z; al = v < .01 ? 0. : mix(.08, 1., v * sqrt(v)) * mix(.95, .14, halo) * strength * (1. - haze(vec3(r.xy, 0.)));
        gl_Position = al == 0. ? vec4(2., 2., 2., 1.) : vp * vec4(r.xy, 0., 1.);
      }`,
    `in vec2 uv; flat in float L, al; uniform float halo; out vec4 o;
      void main() {
        float x = max(max(-uv.x, uv.x - L), 0.), d = length(vec2(x, uv.y)), a = (halo > .5 ? pow(max(0., 1. - d), 1.5) : smoothstep(1., .72, d)) * al;
        o = vec4(c_ride.rgb * a, a * mix(1., .75, DARK));
      }`],
    path: [`layout(location=0) in vec4 ab; layout(location=1) in vec4 more; layout(location=2) in vec4 paint; out vec2 uv; flat out float L; flat out vec4 col; out float at_; flat out vec2 stop; flat out float hp;
      void main() {
        float thin; vec3 r = ribbon(ab.xy, ab.zw, 0., more.y * .5 * DPR, 1., uv, hp, thin);
        L = r.z; float len = distance(ab.xy, ab.zw); at_ = more.x + uv.x / max(L, 1e-4) * len;
        stop = vec2(more.z, more.w); col = paint; gl_Position = vp * vec4(r.xy, 0., 1.);
      }`,
    `in vec2 uv; flat in float L; flat in vec4 col; in float at_; flat in vec2 stop; flat in float hp; out vec4 o;
      void main() {
        if (at_ > stop.x) discard;
        float x = max(max(-uv.x, uv.x - L), 0.), a = clamp((1. - length(vec2(x, uv.y))) * (hp + .5), 0., 1.) * col.a;
        if (stop.y > 0.) { float f = abs(fract(at_ / stop.y) - .5) * 2.; a *= smoothstep(.36, .36 + 4. / (hp * 4.), f); }
        o = vec4(col.rgb * a, a);
      }`],
  };

  // ---------- GPU resources ----------
  let prog, ubo, buf, vao, landCount, streetCount, zoneTris, streetCPU, groundCPU, city = null, rise = 0, riseFrom = 0;
  const STATIC = 0x88E4, STREAM = 0x88E0, ARR = 0x8892;
  function compile([v, f]) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, VERT + v], [gl.FRAGMENT_SHADER, HEAD + f]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); gl.attachShader(p, s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s) + src);
    }
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS) && !gl.isContextLost()) throw new Error(gl.getProgramInfoLog(p));
    gl.uniformBlockBinding(p, gl.getUniformBlockIndex(p, 'Frame'), 0);
    const u = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i++) { const a = gl.getActiveUniform(p, i); if (!a.name.includes('.') && !COLORS.includes(a.name.slice(2))) u[a.name] = gl.getUniformLocation(p, a.name); }
    return { p, u };
  }
  // attrs: [location, size, type, normalized, offset]; per 1 advances per instance
  function layout(b, stride, attrs, per, index) {
    const v = gl.createVertexArray(); gl.bindVertexArray(v); gl.bindBuffer(ARR, b);
    for (const [loc, n, type, norm, off] of attrs) { gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, n, type, norm, stride, off); gl.vertexAttribDivisor(loc, per); }
    if (index) gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, index);
    gl.bindVertexArray(null);
    return v;
  }
  const buffer = (data, use = STATIC, target = ARR) => { const b = gl.createBuffer(); gl.bindBuffer(target, b); if (data) gl.bufferData(target, data, use); return b; };

  // Ear clipping on a counter-clockwise ring. xy holds pairs from point a to point b; writes triangles of point numbers.
  function clip(xy, a, b, out, o) {
    let n = b - a; const next = [], prev = [];
    for (let i = 0; i < n; i++) { next.push((i + 1) % n); prev.push((i + n - 1) % n); }
    const X = i => xy[2 * (a + i)], Y = i => xy[2 * (a + i) + 1], side = (i, j, k) => (X(j) - X(i)) * (Y(k) - Y(i)) - (Y(j) - Y(i)) * (X(k) - X(i));
    let i = 0, miss = 0;
    while (n > 3) {
      const p = prev[i], q = next[i], s = side(p, i, q); let ear = s > 0;
      if (ear) for (let k = next[q]; k !== p; k = next[k])
        if (side(p, i, k) >= 0 && side(i, q, k) >= 0 && side(q, p, k) >= 0 && !(X(k) === X(p) && Y(k) === Y(p)) && !(X(k) === X(q) && Y(k) === Y(q))) { ear = false; break; }
      if (ear || s === 0 || miss > n) {        // a tangled ring still ends: cut where we are
        out[o++] = a + p; out[o++] = a + i; out[o++] = a + q;
        next[p] = q; prev[q] = p; n--; miss = 0; i = q;
      } else { i = q; miss++; }
    }
    out[o++] = a + prev[i]; out[o++] = a + i; out[o++] = a + next[i];
    return o;
  }
  function mesh(start, xy, height, limit) {    // runs in a worker: walls as instances, roofs as indexed triangles
    const n = height.length, big = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      let A = 0;
      for (let k = start[i], j = start[i + 1] - 1; k < start[i + 1]; j = k++) A += xy[2 * j] * xy[2 * k + 1] - xy[2 * k] * xy[2 * j + 1];
      big[i] = Math.abs(A) * Math.sqrt(height[i]);
    }
    let floor = 0;
    if (limit < n) floor = Float32Array.from(big).sort()[n - limit];
    let corners = 0, tris = 0;
    for (let i = 0; i < n; i++) if (big[i] >= floor) { corners += start[i + 1] - start[i]; tris += start[i + 1] - start[i] - 2; }
    const wall = new ArrayBuffer(corners * 12), wi = new Int16Array(wall), wu = new Uint16Array(wall), wb = new Uint8Array(wall);
    const roof = new ArrayBuffer(corners * 8), ri = new Int16Array(roof), ru = new Uint16Array(roof), rb = new Uint8Array(roof);
    const tri = new Uint32Array(tris * 3); let c = 0, t = 0;
    for (let i = 0; i < n; i++) if (big[i] >= floor) {
      const a = start[i], b = start[i + 1], h = height[i], first = c;
      const late = Math.min(255, Math.max(0, Math.round((xy[2 * a + 1] + 23000) / 44000 * 215 + (i * 7919 % 40)))), tone = i * 104729 % 256;
      for (let k = a; k < b; k++, c++) {
        const j = k + 1 < b ? k + 1 : a;
        wi[6 * c] = xy[2 * k]; wi[6 * c + 1] = xy[2 * k + 1]; wi[6 * c + 2] = xy[2 * j]; wi[6 * c + 3] = xy[2 * j + 1];
        wu[6 * c + 4] = h; wb[12 * c + 10] = late; wb[12 * c + 11] = tone;
        ri[4 * c] = xy[2 * k]; ri[4 * c + 1] = xy[2 * k + 1]; ru[4 * c + 2] = h; rb[8 * c + 6] = late; rb[8 * c + 7] = tone;
      }
      t = clip(ri4(ri, first, c), 0, c - first, tri, t);
      for (let k = t - 3 * (b - a - 2); k < t; k++) tri[k] += first;
    }
    return { wall, roof, tri, corners };
    function ri4(r, a, b) { const o = []; for (let k = a; k < b; k++) o.push(r[4 * k], r[4 * k + 1]); return o; }
  }
  async function raise() {                     // buildings arrive after the first frame
    const d = await LAB.data.load('buildings'), limit = small ? 20000 : 1e9;
    let m;
    try {
      const url = URL.createObjectURL(new Blob([`${clip};${mesh};onmessage=e=>{const m=mesh(...e.data);postMessage(m,[m.wall,m.roof,m.tri.buffer])}`], { type: 'text/javascript' }));
      m = await new Promise((ok, no) => {
        const w = new Worker(url); w.onmessage = e => { ok(e.data); w.terminate(); }; w.onerror = e => { e.preventDefault(); no(e); w.terminate(); };
        w.postMessage([d.start, d.xy, d.height, limit]);
      });
      URL.revokeObjectURL(url);
    } catch { m = mesh(d.start, d.xy, d.height, limit); }
    if (lost) return;
    const S = gl.SHORT, U = gl.UNSIGNED_SHORT, B = gl.UNSIGNED_BYTE;
    const walls = buffer(m.wall), roofs = buffer(m.roof), tri = gl.createBuffer();
    gl.bindVertexArray(null); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, tri); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, m.tri, STATIC);
    city = {
      walls: m.corners, tris: m.tri.length,
      wall: layout(walls, 12, [[0, 4, S, false, 0], [1, 1, U, false, 8], [2, 2, B, true, 10]], 1),
      roof: layout(roofs, 8, [[0, 2, S, false, 0], [1, 1, U, false, 4], [2, 2, B, true, 6]], 0, tri),
    };
    rise = LAB.reduced() ? 1 : 0; riseFrom = 0; draw();
  }

  function survey() {                          // land, coast and streets, once, from the core pack
    const c = LAB.world.core, zones = LAB.world.zones, pts = [], tri = [], edge = new Map(), coast = [];
    const add = (x, y, k) => pts.push(x, y, k);
    for (const [x, y] of [[-2e5, -2e5], [2e5, -2e5], [2e5, 2e5], [-2e5, -2e5], [2e5, 2e5], [-2e5, 2e5]]) add(x, y, 0);
    zoneTris = {}; outline = [];
    const key = p => Math.round(p[0] * 2) + ',' + Math.round(p[1] * 2);
    for (const [id, z] of Object.entries(zones)) {
      const from = pts.length / 3, main = z.eligible || PARKS.has(+id);
      for (let r of z.rings) {
        r = r.slice(); if (key(r[0]) === key(r[r.length - 1])) r.pop();
        let A = 0; for (let i = 0, j = r.length - 1; i < r.length; j = i++) A += r[j][0] * r[i][1] - r[i][0] * r[j][1];
        if (A < 0) r.reverse();
        tri.length = 0; clip(r.flat(), 0, r.length, tri, 0);
        for (const i of tri) add(r[i][0], r[i][1], PARKS.has(+id) ? 2 : 1);
        for (let i = 0; i < r.length; i++) { const a = key(r[i]), b = key(r[(i + 1) % r.length]), k = a < b ? a + b : b + a; edge.has(k) ? edge.set(k, null) : edge.set(k, [...r[i], ...r[(i + 1) % r.length]]); }
        if (main) outline.push(...r.filter((_, i) => i % 6 === 0));
      }
      zoneTris[id] = [from, pts.length / 3 - from];
    }
    for (const e of edge.values()) if (e) coast.push(...e, 5);
    groundCPU = new Float32Array(pts);

    // No street class is saved, so it is read from the arcs: fast roads cost less than their length,
    // two-way streets carry two arcs, and avenues follow the island.
    const nl = c.lineStart.length - 1, ways = new Uint8Array(nl), fast = new Float32Array(nl), L = c.linePts, seg = [];
    const long = l => { let s = 0; for (let i = c.lineStart[l] + 1; i < c.lineStart[l + 1]; i++) s += Math.hypot(L[2 * i] - L[2 * i - 2], L[2 * i + 1] - L[2 * i - 1]) / 2; return s; };
    for (let a = 0; a < c.arcLine.length; a++) { const l = c.arcLine[a]; ways[l]++; fast[l] = long(l) / c.arcLen[a]; }
    for (let l = 0; l < nl; l++) {
      if (!ways[l]) continue;
      const a = c.lineStart[l], b = c.lineStart[l + 1] - 1, dir = Math.atan2(L[2 * b] - L[2 * a], L[2 * b + 1] - L[2 * a + 1]) / RAD;
      const off = Math.abs(((dir - NORTH) % 180 + 270) % 180 - 90), avenue = off < 9 && L[2 * a + 1] > -13500;
      const w = fast[l] > 1.6 ? 20 : fast[l] > 1.1 ? 11 : avenue ? 20 : ways[l] > 1 ? 16 : 9.5;
      for (let i = a; i < b; i++) seg.push(L[2 * i] / 2, L[2 * i + 1] / 2, L[2 * i + 2] / 2, L[2 * i + 3] / 2, w);
    }
    streetCPU = { seg: new Float32Array(seg), coast: new Float32Array(coast) };
  }

  let gainCPU = null, views = [];              // one view per visible evening
  const riderCPU = new Map();                  // world name -> its rider times
  function setup() {
    const f = gl.FLOAT;
    prog = Object.fromEntries(Object.entries(SHADERS).map(([k, s]) => [k, compile(s)]));
    ubo = buffer(null, STREAM, gl.UNIFORM_BUFFER); gl.bufferData(gl.UNIFORM_BUFFER, frame.byteLength, STREAM);
    gl.bindBufferBase(gl.UNIFORM_BUFFER, 0, ubo);
    const line = [[0, 4, f, false, 0], [1, 1, f, false, 16]], path = [[0, 4, f, false, 0], [1, 4, f, false, 16], [2, 4, f, false, 32]];
    const mark = [[0, 2, f, false, 0], [1, 4, f, false, 8]];
    buf = { path: buffer(null), zone: buffer(null), outcome: buffer(null), focus: buffer(null) };
    vao = {
      land: layout(buffer(groundCPU), 12, [[0, 2, f, false, 0], [1, 1, f, false, 8]], 0),
      street: layout(buffer(streetCPU.seg), 20, line, 1), coast: layout(buffer(streetCPU.coast), 20, line, 1),
      path: layout(buf.path, 48, path, 1), zone: layout(buf.zone, 48, path, 1),
      outcome: layout(buf.outcome, 24, mark, 1), focus: layout(buf.focus, 24, mark, 1),
    };
    landCount = groundCPU.length / 3; streetCount = streetCPU.seg.length / 5;
    glowReady = null; views = []; city = null;
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.enable(gl.BLEND); gl.cullFace(gl.BACK);
    uploadPaths(); uploadZone(); uploadOutcomes(); uploadFocus();
    if (glow) loadGlow();
    follow();
  }

  // ---------- evenings ----------
  function timetable(w) {                      // rider rows [x, y, asked, ended, dispatched, flags]; missed ones again on their own
    const k = LAB.world.core, xy = LAB.world._.xy(), n = k.riderT.length, all = new Float32Array(n * 6), miss = [];
    for (let i = 0; i < n; i++) {
      const no = w.logCar[i] === 65535, o = 6 * i;
      all[o] = xy[2 * i]; all[o + 1] = xy[2 * i + 1]; all[o + 2] = k.riderT[i]; all[o + 3] = w._end[i];
      all[o + 4] = no ? 1e6 : w.logT[i]; all[o + 5] = (no ? 1 : 0) + (k.scored[i] ? 2 : 0);
      if (no && k.scored[i]) miss.push(i);
    }
    const lost_ = new Float32Array(miss.length * 6);
    miss.forEach((i, j) => lost_.set(all.subarray(6 * i, 6 * i + 6), 6 * j));
    return { all, lost: lost_, ids: Uint32Array.from(miss) };
  }
  function open_(w) {
    if (!riderCPU.has(w.name)) { riderCPU.set(w.name, timetable(w)); if (riderCPU.size > 4) riderCPU.delete([...riderCPU.keys()].find(k => k !== w.name && !views.some(v => v?.world.name === k))); }
    const d = riderCPU.get(w.name), f = gl.FLOAT, C = LAB.world._.CAR * 4, S = LAB.world._.SEG * 4, mark = [[0, 2, f, false, 0], [1, 4, f, false, 8]];
    const b = { all: buffer(d.all), lost: buffer(d.lost), cars: buffer(null), segs: buffer(null) };
    return {
      world: w, ids: d.ids, times: d, b, t: NaN, tail: 0, focus: null, data: LAB.world._.buffers(),
      vao: { all: layout(b.all, 24, mark, 1), lost: layout(b.lost, 24, mark, 1),
        cars: layout(b.cars, C, [[0, 4, f, false, 0], [1, 3, f, false, 16]], 1), segs: layout(b.segs, S, [[0, 4, f, false, 0], [1, 4, f, false, 16]], 1) },
    };
  }
  function close_(v) { if (!v) return; for (const b of Object.values(v.b)) gl.deleteBuffer(b); for (const a of Object.values(v.vao)) gl.deleteVertexArray(a); }
  let asked = 0;
  async function follow() {                    // match the views to store.world and store.compare
    const mine = ++asked, names = [store.world, store.compare].filter(Boolean);
    const ws = await Promise.all(names.map(n => LAB.world.get(n))).catch(e => (console.error(e), null));
    if (!ws || mine !== asked || lost) return;
    const old = views;
    views = ws.map((w, k) => { const i = old.findIndex(v => v && v.world === w && (old.length < 2 || ws[0] !== ws[1] || v === old[k])); if (i < 0) return open_(w); const v = old[i]; old[i] = null; return v; });
    old.forEach(close_);
    uploadOutcomes(); draw();
  }
  let bright = null, focus = null, focusCount = [0, 0];
  function refresh(v) {
    const t = store.t, tail = clamp(cam.dist / 130, 7, 52);
    if (v.t === t && Math.abs(tail / v.tail - 1) < .04 && v.focus === bright) return;
    v.t = t; v.tail = tail; v.focus = bright;
    const d = LAB.world._.sample(v.world, t, tail, v.data, bright);
    gl.bindBuffer(ARR, v.b.cars); gl.bufferData(ARR, d.cars, STREAM, 0, d.nCars * LAB.world._.CAR);
    gl.bindBuffer(ARR, v.b.segs); gl.bufferData(ARR, d.segs, STREAM, 0, d.nSegs * LAB.world._.SEG);
  }

  // ---------- things other parts put on the map ----------
  const INK = { ride: 'ride', miss: 'miss', ink: 'ink', idle: 'idle' }, tint = {};
  let lines = [], pathCount = 0, zoneOn = null, zoneAlpha = 1, zoneCount = 0, outcome = null, outcomeCount = 0, dimTo = 0, dim = 0, glow = null, glowReady = null;
  function rows(items) {
    let n = 0; for (const p of items) n += Math.max(0, p.pts.length / 2 - 1);
    const o = new Float32Array(n * 12); let j = 0;
    for (const p of items) {
      const c = tint[INK[p.color] || 'ink'], q = p.pts; let total = 0, at = 0;
      for (let i = 2; i < q.length; i += 2) total += Math.hypot(q[i] - q[i - 2], q[i + 1] - q[i - 1]);
      const stop = (p.grow ?? 1) >= 1 ? 1e9 : total * p.grow, dash = p.dash === true ? 14 : +(Array.isArray(p.dash) ? p.dash[0] + (p.dash[1] ?? p.dash[0]) : p.dash) || 0;
      if (stop <= 0) continue;
      for (let i = 2; i < q.length; i += 2) {
        const s = Math.hypot(q[i] - q[i - 2], q[i + 1] - q[i - 1]);
        o.set([q[i - 2], q[i - 1], q[i], q[i + 1], at, p.width ?? 3, stop, dash, c[0], c[1], c[2], p.alpha ?? 1], 12 * j++); at += s;
      }
    }
    return [o, j];
  }
  function uploadPaths() {
    const [o, n] = rows(lines); pathCount = n;
    // Dashes are given in px: store them in metres at the current height.
    const m = cam.dist / aim(F, cam, 0, 0).f; for (let i = 0; i < n; i++) o[12 * i + 7] *= m;
    pathScale = cam.dist; gl.bindBuffer(ARR, buf.path); gl.bufferData(ARR, o, STREAM);
  }
  let pathScale = 0;
  function uploadZone() {
    const z = zoneOn && LAB.world.zones[zoneOn];
    const [o, n] = z ? rows(z.rings.map(r => ({ pts: [...r, r[0]].flat(), color: 'ink', width: 1.75, alpha: zoneAlpha * .75 }))) : [new Float32Array(0), 0];
    zoneCount = n; gl.bindBuffer(ARR, buf.zone); gl.bufferData(ARR, o, STREAM);
  }
  function uploadOutcomes() {
    outcomeCount = 0;
    if (!outcome) return;
    const w = (views.find(v => v && v.world.name !== 'split') || views[0])?.world, xy = LAB.world._.xy();
    const { gained = [], lost: gone = [] } = outcome, o = new Float32Array((gained.length + gone.length) * 6);
    let j = 0;
    // Shuffled together: drawing one group last would hide the other and misstate the balance.
    const all = [...[...gone].map(i => [i, 3]), ...[...gained].map(i => [i, 2])].sort((a, b) => (a[0] * 7919 % 10007) - (b[0] * 7919 % 10007) || a[0] - b[0]);
    for (const [i, flag] of all) o.set([xy[2 * i], xy[2 * i + 1], 0, w ? w._end[i] : LAB.world.core.riderT[i] + 600, 0, flag], 6 * j++);
    outcomeCount = j; gl.bindBuffer(ARR, buf.outcome); gl.bufferData(ARR, o, STATIC);
  }
  function uploadFocus() {
    const ids = focus?.riders || []; focusCount[0] = ids.length;
    focusFor = null;
  }
  let focusFor = null;
  function focusRows(v) {                      // focused riders have their own fate in each evening
    if (focusFor === v) return;
    const ids = focus.riders, o = new Float32Array(ids.length * 6);
    for (let j = 0; j < ids.length; j++) o.set(v.times.all.subarray(6 * ids[j], 6 * ids[j] + 6), 6 * j);
    gl.bindBuffer(ARR, buf.focus); gl.bufferData(ARR, o, STREAM); focusFor = v;
  }
  async function loadGlow() {
    if (!gainCPU) {
      const d = await LAB.data.load('gain'), c = LAB.world.core, L = c.linePts, seg = [], of = [];
      for (let k = 0; k < d.arc.length; k++) {   // `arc` names a street line; lo and hi are shares of its length
        const a = c.lineStart[d.arc[k]], b = c.lineStart[d.arc[k] + 1] - 1, len = [0];
        for (let i = a; i < b; i++) len.push(len[len.length - 1] + Math.hypot(L[2 * i + 2] - L[2 * i], L[2 * i + 3] - L[2 * i + 1]));
        const lo = d.lo[k] * len[len.length - 1], hi = d.hi[k] * len[len.length - 1];
        for (let i = 0; i < b - a; i++) {
          const s = Math.max(lo, len[i]), e = Math.min(hi, len[i + 1]), q = 2 * (a + i), n = len[i + 1] - len[i];
          if (e <= s) continue;
          const f = (s - len[i]) / n, g = (e - len[i]) / n;
          seg.push(mix(L[q], L[q + 2], f) / 2, mix(L[q + 1], L[q + 3], f) / 2, mix(L[q], L[q + 2], g) / 2, mix(L[q + 1], L[q + 3], g) / 2); of.push(k);
        }
      }
      gainCPU = { seg: new Float32Array(seg), of: Uint16Array.from(of) };
    }
    if (lost) return;
    if (!glowReady) {
      const f = gl.FLOAT, n = gainCPU.of.length, all = new Float32Array(n * 5);
      for (let i = 0; i < n; i++) all.set(gainCPU.seg.subarray(4 * i, 4 * i + 4), 5 * i);
      const b = buffer(all, STREAM);
      glowReady = { b, all, n, values: null, vao: layout(b, 20, [[0, 4, f, false, 0], [1, 1, f, false, 16]], 1) };
    }
    draw();
  }

  // ---------- drawing ----------
  const colour = s => {
    s = s.trim();
    if (s[0] === '#') { if (s.length < 6) s = '#' + [...s.slice(1)].map(c => c + c).join(''); return [1, 3, 5].map(i => parseInt(s.slice(i, i + 2), 16) / 255); }
    return s.match(/[\d.]+/g).slice(0, 3).map(x => x / 255);
  };
  let dark = 0;
  function paint() {
    const css = getComputedStyle(document.documentElement);
    COLORS.forEach((c, i) => { const v = tint[c] = colour(css.getPropertyValue('--' + c) || '#888'); frame.set(v, 32 + 4 * i); frame[35 + 4 * i] = 1; });
    dark = tint.bg[0] + tint.bg[1] + tint.bg[2] < 1.5 ? 1 : 0;
  }
  function resize() {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    const r = Math.min(2, devicePixelRatio || 1, Math.sqrt(7e6 / (w * h))) * quality;
    if (w === W && h === H && r === ratio) return;
    const at = place; W = w; H = h; ratio = r;
    canvas.width = Math.round(w * r); canvas.height = Math.round(h * r);
    if (at && !flight) { Object.assign(cam, at === 'home' ? homeView() : harborView()); place = at; }
  }
  let pending = 0, before = 0, slow = 0, count = 0, seen = null;
  const watchers = new Set();
  function draw() { if (!pending && gl && !lost) pending = requestAnimationFrame(render); }
  const use = name => { const p = prog[name]; gl.useProgram(p.p); return p.u; };
  const strip = (v, n) => { gl.bindVertexArray(v); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, n); };

  function render(now) {
    pending = 0;
    if (lost) return;
    const dt = Math.min(.05, (now - before) / 1000 || .016), steady = now - before < 100; before = now;
    resize();
    let busy = false;
    if (flight) { fly(now); busy = true; } else busy = glide(dt);
    const [sx, sy] = centre(), k = LAB.reduced() || !count ? 1 : 1 - Math.exp(-dt * 9);
    for (const [i, to] of [[0, sx], [1, sy]]) { shift[i] += (to - shift[i]) * k; if (Math.abs(to - shift[i]) < .3) shift[i] = to; else busy = true; }
    dim += (dimTo - dim) * (LAB.reduced() ? 1 : 1 - Math.exp(-dt * 11)); if (Math.abs(dimTo - dim) < .004) dim = dimTo; else busy = true;
    if (city && rise < 1) { riseFrom ||= now; rise = Math.min(1, (now - riseFrom) / 2600); busy = true; }

    // Everything that every shader reads.
    aim(M, cam, shift[0], shift[1]);
    const near = Math.max(2, M.ez * .12), far = 2.6e5, fx = 2 * M.f / W, fy = 2 * M.f / H, ox = 2 * M.cx / W - 1, oy = 1 - 2 * M.cy / H;
    const a = (far + near) / (far - near), b = -2 * far * near / (far - near);
    const row = (i, x, y, z) => { frame[i] = x; frame[i + 4] = y; frame[i + 8] = z; frame[i + 12] = -(x * M.ex + y * M.ey + z * M.ez); };
    row(0, fx * M.rx - ox * M.nx, fx * M.ry - ox * M.ny, -ox * M.nz);
    row(1, fy * M.ux - oy * M.nx, fy * M.uy - oy * M.ny, fy * M.uz - oy * M.nz);
    row(2, -a * M.nx, -a * M.ny, -a * M.nz); frame[14] += b;
    row(3, -M.nx, -M.ny, -M.nz);
    frame[16] = M.ex; frame[17] = M.ey; frame[18] = M.ez; frame[19] = M.f * ratio;
    frame[20] = canvas.width; frame[21] = canvas.height; frame[22] = ratio; frame[23] = cam.dist;
    frame[24] = cam.dist * 1.25; frame[25] = Math.max(11000, cam.dist * 1.6); frame[26] = M.ez * mix(.2, .4, smooth(400, 4000, cam.dist)) * (1 - .55 * dim); frame[27] = store.t;
    frame[28] = dim; frame[29] = dark; frame[30] = rise; frame[31] = 0;
    gl.bindBuffer(gl.UNIFORM_BUFFER, ubo); gl.bufferSubData(gl.UNIFORM_BUFFER, 0, frame);
    for (const v of views) refresh(v);
    if (pathCount && Math.abs(cam.dist / pathScale - 1) > .02 && lines.some(p => p.dash)) uploadPaths();

    gl.viewport(0, 0, canvas.width, canvas.height); gl.disable(gl.SCISSOR_TEST);
    gl.clearColor(tint.bg[0], tint.bg[1], tint.bg[2], 1); gl.depthMask(true); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.disable(gl.DEPTH_TEST);
    let u = use('ground'); gl.uniform4f(u.tint, 0, 0, 0, 0); gl.bindVertexArray(vao.land); gl.drawArrays(gl.TRIANGLES, 0, landCount);
    if (zoneOn && zoneTris[zoneOn]) { gl.uniform4f(u.tint, tint.ink[0], tint.ink[1], tint.ink[2], .07 * zoneAlpha); gl.drawArrays(gl.TRIANGLES, ...zoneTris[zoneOn]); }
    use('street'); strip(vao.coast, streetCPU.coast.length / 5); strip(vao.street, streetCount);
    if (city) {
      gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL); gl.disable(gl.BLEND);
      use('wall'); gl.enable(gl.CULL_FACE); gl.frontFace(gl.CCW); strip(city.wall, city.walls); gl.disable(gl.CULL_FACE);
      use('roof'); gl.bindVertexArray(city.roof); gl.drawElements(gl.TRIANGLES, city.tris, gl.UNSIGNED_INT, 0);
      gl.enable(gl.BLEND); gl.disable(gl.DEPTH_TEST);
    }
    gl.depthMask(false);
    if (glow && glowReady) {
      if (glowReady.values !== glow.values) {
        const g = glowReady; g.values = glow.values;
        for (let i = 0; i < g.n; i++) g.all[5 * i + 4] = clamp(g.values[gainCPU.of[i]] || 0, 0, 1);
        gl.bindBuffer(ARR, g.b); gl.bufferData(ARR, g.all, STREAM);
      }
      u = use('glow'); gl.uniform1f(u.strength, glow.alpha ?? 1);
      gl.uniform1f(u.halo, 1); strip(glowReady.vao, glowReady.n); gl.uniform1f(u.halo, 0); strip(glowReady.vao, glowReady.n);
    }
    if (zoneCount) { use('path'); strip(vao.zone, zoneCount); }

    const cut = Math.round(clamp(store.wipe, 0, 1) * canvas.width), two = views.length > 1;
    if (two) gl.enable(gl.SCISSOR_TEST);
    for (let i = 0; i < views.length; i++) {
      if (two) gl.scissor(i ? cut : 0, 0, i ? canvas.width - cut : cut, canvas.height);
      evening(views[i]);
    }
    gl.disable(gl.SCISSOR_TEST);
    if (pathCount) { use('path'); strip(vao.path, pathCount); }
    if (focus) {                               // people and cars in focus sit above their lines
      if (two) gl.enable(gl.SCISSOR_TEST);
      for (let i = 0; i < views.length; i++) {
        if (two) gl.scissor(i ? cut : 0, 0, i ? canvas.width - cut : cut, canvas.height);
        if (focusCount[0]) { focusRows(views[i]); u = use('rider'); gl.uniform1i(u.mode, 3); gl.uniform1f(u.strength, 1); gl.uniform1f(u.now, store.t); strip(vao.focus, focusCount[0]); }
      }
      gl.disable(gl.SCISSOR_TEST);
    }
    gl.bindVertexArray(null);
    count++;
    for (const f of [...watchers]) f(now);
    seen?.(); seen = null;

    // If the machine cannot keep up, draw fewer pixels. Text and panels are unaffected.
    if (steady && city && rise === 1) { slow = mix(slow, now - pace > 0 ? now - pace : 16, .05); if (slow > 24 && ++late > 60 && quality > .6) { quality *= .8; late = 0; slow = 16; busy = true; } } else slow = 16;
    pace = now;
    if (busy) draw();
  }
  let pace = 0, late = 0;

  function evening(v) {
    const t = store.t, d = v.data, base = outcome ? .3 : 1, behind = city ? 2 : 1;
    gl.enable(gl.DEPTH_TEST);
    for (let k = behind - 1; k >= 0; k--) {    // first what towers hide, faintly, then what is in the open
      gl.depthFunc(k ? gl.GREATER : gl.LEQUAL);
      let u = use('trail'); gl.uniform1f(u.strength, (k ? .42 : 1) * (outcome ? .6 : 1)); strip(v.vao.segs, d.nSegs);
      u = use('car'); gl.uniform1f(u.strength, (k ? .5 : 1) * (outcome ? .6 : 1)); strip(v.vao.cars, d.nCars);
    }
    gl.disable(gl.DEPTH_TEST);
    const u = use('rider'); gl.uniform1f(u.now, t); gl.uniform1f(u.strength, base);
    const T = LAB.world.core.riderT, f = gl.FLOAT;
    const missed = first(v.times.lost, t);
    if (missed) { gl.uniform1i(u.mode, 1); strip(v.vao.lost, missed); }
    const lo = from(T, t - 650), hi = from(T, t + 1e-6);
    if (hi > lo) {
      gl.uniform1i(u.mode, 0); gl.bindVertexArray(v.vao.all); gl.bindBuffer(ARR, v.b.all);
      gl.vertexAttribPointer(0, 2, f, false, 24, lo * 24); gl.vertexAttribPointer(1, 4, f, false, 24, lo * 24 + 8);
      gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, hi - lo);
    }
    if (outcomeCount) { gl.uniform1i(u.mode, 2); gl.uniform1f(u.strength, 1); gl.uniform1f(u.now, outcome.upTo ?? t); strip(vao.outcome, outcomeCount); }
  }
  const from = (a, t) => { let lo = 0, hi = a.length; while (lo < hi) { const m = lo + hi >> 1; if (a[m] < t) lo = m + 1; else hi = m; } return lo; };
  const first = (a, t) => { let lo = 0, hi = a.length / 6; while (lo < hi) { const m = lo + hi >> 1; if (a[6 * m + 3] <= t) lo = m + 1; else hi = m; } return lo; };

  // ---------- touch ----------
  function pick(px, py) {
    aim(M, cam, shift[0], shift[1]);
    const two = views.length > 1, v = views[two && px > store.wipe * W ? 1 : 0];
    if (!v) return null;
    const w = v.world, t = store.t, T = LAB.world.core.riderT, xy = LAB.world._.xy(), chosen = new Set(focus?.riders), only = dimTo > .5 && focus;
    let best = null, score = 1;                // smaller is closer; 1 is the edge of a 44 px target
    const near = (x, y, m, kind, id, favour) => {
      if (!see(M, x, y, 1)) return;
      const r = Math.max(cam.dist > 5000 ? 12 : 22, Math.min(20, m * M.f / P[2]) + 4), s = Math.hypot(P[0] - px, P[1] - py) / r;
      if (s < 1 && s * favour < score) { score = s * favour; best = { kind, id, world: w.name }; }
    };
    if (outcome) for (const ids of [outcome.gained || [], outcome.lost || []]) for (const i of ids) { if ((outcome.upTo ?? t) >= T[i]) near(xy[2 * i], xy[2 * i + 1], 6, 'rider', i, .5); }
    for (const i of chosen) near(xy[2 * i], xy[2 * i + 1], 6, 'rider', i, .3);
    if (!only) {
      for (let i = from(T, t - 600), e = from(T, t + 1e-6); i < e; i++) if (w._end[i] > t || w.logCar[i] === 65535) near(xy[2 * i], xy[2 * i + 1], 6, 'rider', i, .7);
      for (let j = 0, e = first(v.times.lost, t); j < e; j++) { const i = v.ids[j]; near(xy[2 * i], xy[2 * i + 1], 6, 'rider', i, .7); }
    }
    for (let c = 0; c < w.nCars; c++) {
      if (only && !bright?.[c]) continue;
      if (t < w.carFree[c]) continue;
      const q = LAB.world.car(w, c, t);
      if (q.state !== 'absent') near(q.x, q.y, 5, 'car', c, only ? .8 : 1);
    }
    if (best) return best;
    const g = ground(M, px, py), id = LAB.world.zoneAt(g[0], g[1]);
    return id === null ? null : { kind: 'zone', id, world: w.name };
  }

  const off = (set, f) => { set.add(f); return () => set.delete(f); };
  LAB.map = {
    el: null,
    async init(el) {
      canvas = LAB.map.el = el;
      await LAB.world.init();
      small = Math.min(innerWidth, innerHeight) < 600 || (navigator.deviceMemory || 8) <= 4;
      gl = canvas.getContext('webgl2', { alpha: false, antialias: true, powerPreference: 'high-performance' });
      if (!gl) throw new Error('This browser cannot draw the map (WebGL 2 is off).');
      paint(); resize(); survey(); setup();
      Object.assign(cam, harborView()); place = 'harbor';
      hands();
      canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); lost = true; });
      canvas.addEventListener('webglcontextrestored', () => { lost = false; pending = 0; focusFor = null; setup(); raise(); draw(); });
      matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { paint(); uploadPaths(); uploadZone(); draw(); });
      new ResizeObserver(draw).observe(canvas);
      LAB.store.on(['world', 'compare'], follow);
      LAB.store.on(['t', 'wipe'], draw);
      await follow();
      await new Promise(ok => { seen = ok; draw(); });
      raise().catch(e => console.error(e));
    },
    flyTo, cancel, view: () => ({ ...cam }),
    home: ms => goTo('home', ms), harbor: ms => goTo('harbor', ms),
    setInsets(o) {
      const same = ['left', 'right', 'top', 'bottom'].every(k => (o[k] ?? 0) === inset[k]);
      if (same) return;
      for (const k in inset) inset[k] = o[k] ?? 0;
      if (place === 'home' && !flight) goTo('home', count ? 500 : 0); else if (flight?.name === 'home') goTo('home', 900);
      draw();
    },
    project(x, y, z = 0) { aim(M, cam, shift[0], shift[1]); const front = see(M, x, y, z); return { x: P[0], y: P[1], visible: front && P[0] >= 0 && P[0] <= W && P[1] >= 0 && P[1] <= H }; },
    unproject(px, py) { aim(M, cam, shift[0], shift[1]); return ground(M, px, py).slice(); },
    pick, onTap: f => off(taps, f), onFrame: f => off(watchers, f),
    dim(k) { dimTo = clamp(+k || 0, 0, 1); draw(); },
    focus(f) {
      focus = f; bright = null; focusFor = null;
      if (f?.cars?.length) { bright = new Uint8Array(12000); for (const c of f.cars) bright[c] = 1; }
      uploadFocus(); draw();
    },
    paths(p) { lines = p || []; uploadPaths(); draw(); },
    outcomes(o) { const same = o && outcome && o.gained === outcome.gained && o.lost === outcome.lost; outcome = o; if (!same) uploadOutcomes(); draw(); },
    streets(s) { glow = s ? { values: s.values, alpha: s.alpha } : null; if (glowReady) glowReady.values = null; if (glow && !glowReady) loadGlow(); draw(); },
    zone(id, { alpha = 1 } = {}) { zoneOn = id; zoneAlpha = alpha; uploadZone(); draw(); },
    redraw: draw,
    _: { stats: () => ({ frames: count, quality, ratio, walls: city?.walls || 0, cars: views.map(v => v.data.nCars), segs: views.map(v => v.data.nSegs) }) },
  };
})();
