// Shared state and data loading. Classic scripts so the page also opens from disk.
window.LAB = window.LAB || {};

LAB.store = (() => {
  const state = {
    scene: 'evening',   // evening | rider | drivers | evidence
    t: 3600,            // seconds after 16:00 New York time; 3600 is 17:00
    playing: false,
    speed: 60,          // simulated seconds per real second
    world: 'split',     // evening shown on the left, or alone
    compare: null,      // null or the evening shown to the right of the divider
    wipe: 0.5,          // divider position, 0 left edge to 1 right edge
    rider: null,        // selected rider id
    drop: null,         // zone id that received ten extra cars
  };
  const listeners = new Set();
  return {
    state,
    set(patch) {
      const changed = Object.keys(patch).filter(k => !Object.is(state[k], patch[k]));
      if (!changed.length) return;
      Object.assign(state, patch);
      for (const l of [...listeners]) if (!l.keys || l.keys.some(k => changed.includes(k))) l.fn(state, changed);
    },
    on(keys, fn) {      // keys: array of names, or null for everything. Returns an unsubscribe function.
      const l = { keys, fn };
      listeners.add(l);
      return () => listeners.delete(l);
    },
  };
})();

LAB.T_START = 3600; LAB.T_END = 11400;   // 17:00 to 19:10, when the last scored request resolves
LAB.clock = (t, sec) => {
  const s = Math.floor(t) + 57600, p = n => String(n).padStart(2, '0');
  return p(Math.floor(s / 3600)) + ':' + p(Math.floor(s / 60) % 60) + (sec ? ':' + p(s % 60) : '');
};
LAB.fmt = (n, d = 0) => n.toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
LAB.signed = (n, d = 0) => (n > 0 ? '+' : n < 0 ? '−' : '') + LAB.fmt(Math.abs(n), d);
LAB.reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

LAB.data = (() => {
  const cache = new Map(), waiting = new Map();
  const types = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array, f4: Float32Array, f8: Float64Array };
  window.LAB_DATA = async (name, b64) => {
    const w = waiting.get(name);
    if (!w) return;
    try {
      const z = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      const raw = await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      const k = new DataView(raw).getUint32(0, true);
      const head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, k)));
      const out = { meta: head.meta };
      for (const [key, [type, at, shape]] of Object.entries(head.arrays))
        out[key] = new types[type](raw, 4 + k + at, shape.reduce((a, b) => a * b, 1));
      w.resolve(out);
    } catch (e) { w.reject(e); }
  };
  return {
    load(name) {          // 'core', 'worlds-index', 'worlds/pooled', 'worlds/plus10-163', 'graphs', 'gain', 'evidence', 'buildings'
      if (!cache.has(name)) cache.set(name, new Promise((resolve, reject) => {
        waiting.set(name, { resolve, reject });
        const s = document.createElement('script');
        s.src = 'data/' + name + '.js';
        s.onload = () => s.remove();
        s.onerror = () => { cache.delete(name); reject(new Error('Could not load ' + name)); };
        document.head.append(s);
      }));
      return cache.get(name);
    },
  };
})();
