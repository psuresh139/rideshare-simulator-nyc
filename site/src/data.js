// Loads the packed study files. Classic scripts, so the page also opens straight from disk.
window.LAB = { T_START: 3600, T_END: 11400 };          // seconds after 16:00: 17:00 to 19:10
LAB.data = (() => {
  const cache = new Map(), waiting = new Map();
  const types = { u1: Uint8Array, i1: Int8Array, u2: Uint16Array, i2: Int16Array, u4: Uint32Array, i4: Int32Array, f4: Float32Array, f8: Float64Array };
  window.LAB_DATA = async (name, b64) => {             // every file in data/ calls this
    const w = waiting.get(name);
    if (!w) return;
    try {
      const z = Uint8Array.from(atob(b64), c => c.charCodeAt(0));
      const raw = await new Response(new Blob([z]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
      const k = new DataView(raw).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(raw, 4, k)));
      const out = { meta: head.meta };
      for (const [key, [type, at, shape]] of Object.entries(head.arrays)) out[key] = new types[type](raw, 4 + k + at, shape.reduce((a, b) => a * b, 1));
      w.resolve(out);
    } catch (e) { w.reject(e); }
  };
  return { load(name) {
    if (!cache.has(name)) cache.set(name, new Promise((resolve, reject) => {
      waiting.set(name, { resolve, reject });
      const s = document.createElement('script');
      s.src = 'data/' + name + '.js'; s.onload = () => s.remove();
      s.onerror = () => { cache.delete(name); reject(new Error('Could not load data/' + name + '.js')); };
      document.head.append(s);
    }));
    return cache.get(name);
  } };
})();
