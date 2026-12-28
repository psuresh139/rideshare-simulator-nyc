// Chrome around the map: scenes, time, comparison, opening, deep links. Everything else asks for its own panel.
(() => {
  const S = LAB.store, st = S.state, $ = (sel, el = document) => el.querySelector(sel);
  const STEP = 10, RIDERS = 28102;
  const RULES = {
    pooled: { menu: 'Pool both apps', note: 'Any car can take any rider', side: 'Pooled', live: 'with both apps pooled' },
    half: { menu: 'Half the drivers on both apps', note: 'The other half stay on one app', side: 'Half on both', live: 'with half the drivers on both apps' },
    batch30: { menu: 'Dispatch every 30 seconds', note: 'Instead of every 10 seconds', side: 'Every 30 s', live: 'dispatching every 30 seconds' },
    cap600: { menu: 'Accept pickups up to 10 minutes', note: 'Instead of up to 8 minutes', side: 'Up to 10 min', live: 'accepting pickups up to 10 minutes' },
  };
  const icon = d => `<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${d}</svg>`;
  const PLAY = icon('<path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/>'), PAUSE = icon('<path d="M8.5 6v12M15.5 6v12" stroke-width="4" stroke-linecap="butt"/>');
  let base, other = null, otherName = null, el = {}, opening = false, outcomes = false, diff = null, size = { w: 0 }, hinted = false, stash = null;

  const clampT = t => Math.max(LAB.T_START, Math.min(LAB.T_END, t));
  const at = (world, key, t = st.t) => { const s = world.series, a = s[key]; return a[Math.max(0, Math.min(a.length - 1, Math.floor((t - s.t0) / s.step)))]; };
  const ruleOf = name => RULES[name] || { side: 'Ten more cars', live: 'with ten more cars' };
  const plural = (n, one, many) => LAB.fmt(n) + ' ' + (n === 1 ? one : many);

  // Scored riders with a car on its way, every ten seconds. Same people as the waiting and missed counts.
  function onTheWay(world) {
    const { core } = LAB.world, n = world.series.waiting.length, out = new Int32Array(n + 1);
    const k = t => Math.max(0, Math.min(n, Math.ceil((t - LAB.T_START) / STEP)));
    for (let i = 0; i < core.scored.length; i++) {
      if (!core.scored[i] || world.logCar[i] === 65535) continue;
      out[k(world.logT[i])]++; out[k(world.logT[i] + world.logEta[i])]--;
    }
    for (let i = 1; i <= n; i++) out[i] += out[i - 1];
    return out;
  }

  function build() {
    const ui = document.getElementById('ui');
    const root = document.createElement('div');
    root.className = 'sh';
    root.innerHTML = `
      <div class="sh-top">
        <header class="sh-title glass">
          <button class="sh-back" type="button" hidden>${icon('<path d="M14.5 5.5 8 12l6.5 6.5"/>')}Back</button>
          <h1><a href="index.html" style="color:inherit;text-underline-offset:3px">rideshare-simulator-nyc</a></h1>
          <button class="sh-about" type="button">Simulated from recorded trips</button>
        </header>
        <nav class="sh-nav glass" aria-label="Views">
          <div class="seg">
            <button type="button" data-scene="evening">Evening</button><button type="button" data-scene="drivers">Drivers</button><button type="button" data-scene="evidence">Evidence</button>
          </div>
          <button class="sh-cmp" type="button" aria-expanded="false" aria-controls="sh-menu">${icon('<rect x="4" y="5" width="16" height="14" rx="3"/><path d="M12 3v18"/>')}Compare</button>
        </nav>
        <div class="sh-menu glass" id="sh-menu" role="group" aria-label="Compare with another rule" hidden>
          <p>Same people, one rule changed</p>
          ${Object.entries(RULES).map(([k, r]) => `<button type="button" data-rule="${k}"><b>${r.menu}</b><span>${r.note}</span></button>`).join('')}
        </div>
      </div>
      <div class="sh-divide" hidden>
        <span class="sh-side left">Two separate apps</span>
        <button class="sh-handle glass" type="button" role="slider" aria-label="Divider between the two evenings" aria-valuemin="0" aria-valuemax="100">${icon('<path d="M9 7l-5 5 5 5M15 7l5 5-5 5"/>')}</button>
        <span class="sh-side right"></span>
      </div>
      <p class="sh-hint glass" hidden>Tap an orange mark to see why</p>
      <section class="sh-time glass" aria-label="Time">
        <div class="sh-result" hidden>
          <p></p>
          <p class="key" hidden><span><i class="k-gain"></i>Gained a ride</span><span><i class="k-miss"></i>Lost a ride</span></p>
          <div><button type="button" class="sh-who" aria-pressed="false">Show who changed</button><button type="button" class="sh-stop">Stop comparing</button></div>
        </div>
        <div class="sh-now">
          <button class="btn icon sh-play" type="button" aria-label="Play">${PLAY}</button>
          <time class="sh-clock num"></time>
          <dl class="sh-counts sh-both num" hidden>
            <div><dt><i class="k-miss"></i>missed, two separate apps</dt><dd data-n="missA"></dd></div>
            <div><dt><i class="k-miss"></i><span data-n="sideB"></span></dt><dd data-n="missB"></dd></div>
          </dl>
          <dl class="sh-counts sh-one num">
            <div><dt><i class="k-wait"></i>waiting</dt><dd data-n="waiting"></dd></div>
            <div><dt>with a car coming</dt><dd data-n="way"></dd></div>
            <div><dt><i class="k-miss"></i>missed so far</dt><dd data-n="missed"></dd></div>
          </dl>
          <div class="seg sh-speed" role="group" aria-label="Speed">
            ${[30, 60, 180].map(v => `<button type="button" data-speed="${v}" aria-label="${v} times real speed">${v}×</button>`).join('')}
          </div>
        </div>
        <div class="sh-track" tabindex="0" role="slider" aria-label="Time of evening" aria-valuemin="${LAB.T_START}" aria-valuemax="${LAB.T_END}">
          <svg aria-hidden="true"></svg><output class="sh-tip" hidden></output>
        </div>
      </section>
      <section class="sh-open glass" hidden>
        <p>Between five and seven, 28,102 people in Manhattan ask for a car, and in this simulation <span class="sh-lost"></span> never get one.</p>
        <div><button class="btn primary" type="button">${PLAY}Play</button><button class="sh-about" type="button">Simulated from recorded trips</button></div>
      </section>
      <p class="sr" aria-live="polite"></p>
      <dialog class="sh-dialog" aria-labelledby="sh-about-h">
        <h2 id="sh-about-h">What you are looking at</h2>
        <p>Requests, pickup zones and trip lengths come from completed trips on 6 February 2024, published by the New York City Taxi and Limousine Commission.</p>
        <p>Exact curb positions, the 4,000 starting cars, the app each car works for, dispatch and routes are simulated.</p>
        <p>“Missed” means missed in this simulation. Every one of these people finished a trip in real life, and people who gave up are not in the data.</p>
        <p>Counts cover ${LAB.fmt(RIDERS)} requests made from 17:00 to 19:00. A rider is missed after waiting ten minutes. Cars follow the shortest legal route at a steady speed, and the route with a passenger is illustrative.</p>
        <p>Nothing here measures how Uber or Lyft performed. Their names mark which cars a rider could be given.</p>
        <button class="btn primary" type="button">Done</button>
      </dialog>`;
    ui.prepend(root);
    for (const [k, s] of Object.entries({ root: null, top: '.sh-top', title: '.sh-title', back: '.sh-back', nav: '.sh-nav', cmp: '.sh-cmp', menu: '.sh-menu', divide: '.sh-divide',
      handle: '.sh-handle', left: '.sh-side.left', right: '.sh-side.right', hint: '.sh-hint', time: '.sh-time', result: '.sh-result', who: '.sh-who', stop: '.sh-stop', play: '.sh-play',
      clock: '.sh-clock', track: '.sh-track', svg: '.sh-track svg', tip: '.sh-tip', open: '.sh-open', live: '[aria-live]', dialog: '.sh-dialog' })) el[k] = s ? $(s, root) : root;
    el.counts = Object.fromEntries([...root.querySelectorAll('[data-n]')].map(n => [n.dataset.n, n]));
  }

  // The scrubber is the chart: two strips over one time axis, each with its own labelled range.
  function drawTrack() {
    const w = Math.round(el.track.clientWidth);
    if (!w) return;
    const phone = innerWidth < 600, g = phone ? 62 : 104, H1 = phone ? 34 : 42, H2 = 34, gap = 8, y2 = H1 + gap, h = y2 + H2 + 22, r = 9;
    const s = base.series, n = s.waiting.length, X = t => g + (t - LAB.T_START) / (LAB.T_END - LAB.T_START) * (w - g - r);
    const top1 = Math.max(...s.waiting), top2 = at(base, 'missed', LAB.T_END);
    // Comparing: the two totals nearly coincide, so the lower strip shows their difference around zero.
    const gap2 = other ? Float32Array.from(s.missed, (m, i) => m - other.series.missed[i]) : null, hi = gap2 ? Math.max(1, ...gap2) : 0, lo = gap2 ? Math.min(0, ...gap2) : 0;
    const zero = y2 + 2 + hi / (hi - lo || 1) * (H2 - 4), D = v => zero - v / (hi - lo || 1) * (H2 - 4);
    const half = up => { let d = `M${g} ${zero}`; for (let i = 0; i < n; i++) d += `L${X(s.t0 + i * s.step).toFixed(1)} ${D(up ? Math.max(0, gap2[i]) : Math.min(0, gap2[i])).toFixed(1)}`; return d + `L${X(s.t0 + (n - 1) * s.step).toFixed(1)} ${zero}Z`; };
    const line = (a, top, y, hh) => { let d = ''; for (let i = 0; i < n; i++) d += (i ? 'L' : 'M') + X(s.t0 + i * s.step).toFixed(1) + ' ' + (y + hh - 1 - a[i] / top * (hh - 3)).toFixed(1); return d; };
    const wait = line(s.waiting, top1, 0, H1), miss = line(s.missed, top2, y2, H2), end = X(s.t0 + (n - 1) * s.step), close = y => `L${end} ${y}L${g} ${y}Z`;
    const marks = c => `<g class="${c}"><path class="wait" d="${wait + close(H1)}"/><path class="waitline" d="${wait}"/>${other ? `<path class="gain" d="${half(true)}"/><path class="loss" d="${half(false)}"/>` : `<path class="missarea" d="${miss + close(y2 + H2)}"/><path class="miss" d="${miss}"/>`}</g>`;
    const ticks = [3600, 5400, 7200, 9000, 10800].map((t, i) => phone && i % 2 ? '' : `<path class="tick" d="M${X(t)} 0V${y2 + H2}"/><text x="${X(t)}" y="${h - 4}" text-anchor="${i ? 'middle' : 'start'}">${LAB.clock(t)}</text>`).join('');
    el.svg.setAttribute('viewBox', `0 0 ${w} ${h}`); el.svg.setAttribute('height', h);
    el.svg.innerHTML = `<defs><clipPath id="sh-past"><rect x="0" y="-10" width="0" height="${h + 20}"/></clipPath></defs>
      <path class="base" d="M${g} ${H1}H${w - r}M${g} ${other ? zero : y2 + H2}H${w - r}"/>${ticks}${marks('ahead')}<g clip-path="url(#sh-past)">${marks('past')}</g>
      <text class="name" x="0" y="${H1 / 2 - 2}">Waiting</text><text x="0" y="${H1 / 2 + 14}">0–${LAB.fmt(top1)}</text>
      <text class="name" x="0" y="${y2 + 14}">${other ? (phone ? 'Rides +/−' : 'Rides gained') : phone ? 'Missed' : 'Missed so far'}</text><text x="0" y="${y2 + 30}">${other ? `${LAB.signed(lo)} to ${LAB.signed(hi)}` : '0–' + LAB.fmt(top2)}</text>
      <path class="ghost" d="M0 0V${y2 + H2}" hidden/><g class="head"><path d="M0 0V${y2 + H2}"/><circle cy="${H1 + gap / 2}" r="${r - 1}"/></g>`;
    size = { w, g, r, X, T: x => clampT(LAB.T_START + (x - g) / (w - g - r) * (LAB.T_END - LAB.T_START)), clip: $('#sh-past rect', el.svg), head: $('.head', el.svg), ghost: $('.ghost', el.svg) };
    showTime();
  }

  const text = (n, v) => { if (n.textContent !== v) n.textContent = v; };
  function showTime() {
    const t = st.t;
    const c = LAB.clock(t, true);
    if (el.clock.dataset.c !== c) { el.clock.dataset.c = c; el.clock.dateTime = c; el.clock.innerHTML = `${c.slice(0, 5)}<span>${c.slice(5)}</span>`; }
    const k = Math.floor((t - LAB.T_START) / STEP);
    text(el.counts.waiting, LAB.fmt(at(base, 'waiting')));
    text(el.counts.way, LAB.fmt(Math.max(0, base.way[Math.max(0, Math.min(base.way.length - 2, k))])));
    text(el.counts.missed, LAB.fmt(at(base, 'missed')));
    if (size.w) {
      const x = size.X(t);
      size.clip.setAttribute('width', x); size.head.setAttribute('transform', `translate(${x} 0)`);
    }
    if (!st.playing || !(k % 6)) { el.track.setAttribute('aria-valuenow', Math.round(t)); el.track.setAttribute('aria-valuetext', `${c}, ${LAB.fmt(at(base, 'waiting'))} waiting, ${LAB.fmt(at(base, 'missed'))} missed`); }
    if (other) { showResult(); text(el.counts.missA, LAB.fmt(at(base, 'missed'))); text(el.counts.missB, LAB.fmt(at(other, 'missed'))); const side = ruleOf(otherName).side; text(el.counts.sideB, 'missed, ' + side[0].toLowerCase() + side.slice(1)); }
    if (outcomes) showOutcomes();
    if (!hinted && !opening && st.scene === 'evening' && !st.compare && st.playing && at(base, 'missed') >= 60) hint();
  }

  function difference() {     // Signed for the rule: fewer missed is a gain for the second evening.
    const d = at(base, 'missed') - at(other, 'missed');
    return { d, words: d ? `${LAB.fmt(Math.abs(d))} ${d > 0 ? 'fewer' : 'more'} missed` : 'Same number missed' };
  }
  function showResult() {
    const p = $('p', el.result), r = ruleOf(otherName), { words } = difference(), done = st.t >= LAB.T_END - STEP;
    let s;
    if (done && diff) {
      const g = diff.gained.length, l = diff.lost.length, net = g - l;
      s = `${plural(g, 'rider', 'riders')} gained a ride. ${plural(l, 'other', 'others')} lost theirs. `;
      s += otherName === 'cap600' ? `That is ${LAB.fmt(net)} more rides, but the average wait rose by ${Math.round(other.info.waitDelta)} seconds.`
        : net ? `That is ${plural(Math.abs(net), net > 0 ? 'more ride' : 'fewer ride', net > 0 ? 'more rides' : 'fewer rides')} overall.` : 'The total did not change.';
    } else s = `${words} so far ${r.live}`;
    text(p, s);
    text(el.right, r.side); el.handle.setAttribute('aria-valuetext', `${Math.round(st.wipe * 100)} percent. ${words} ${r.live}`);
  }
  function showKey() { el.who.setAttribute('aria-pressed', outcomes); const k = $('.key', el.result); if (k.hidden !== !outcomes) { k.hidden = !outcomes; placeDivider(); insets(); } }
  function showOutcomes() {
    showKey();
    LAB.map.outcomes(outcomes && diff && st.scene === 'evening' && st.compare ? { gained: diff.gained, lost: diff.lost, upTo: st.t } : null);
  }

  let ask = 0;
  async function setOther() {
    const name = st.compare, mine = ++ask;
    if (st.world !== base.name) {       // The rider view can replay another rule. The timeline follows it.
      const w = await LAB.world.get(st.world).catch(() => base);
      if (mine !== ask) return;
      w.way ||= onTheWay(w); base = w; other = otherName = diff = null;
    }
    if (!name) { other = otherName = diff = null; }
    else if (name !== otherName) {
      const w = await LAB.world.get(name).catch(e => { console.error(e); return null; });
      if (mine !== ask) return;
      if (!w) { S.set({ compare: null }); return; }
      other = w; otherName = name; diff = LAB.world.diff(base, w);
    }
    if (outcomes && !other) { outcomes = false; showKey(); LAB.map.outcomes(null); }
    layout(); drawTrack(); if (outcomes) showOutcomes();
  }

  function layout() {
    const scene = st.scene, evening = scene === 'evening', cmp = evening && !!other;
    document.body.dataset.scene = scene; document.body.dataset.opening = opening;
    el.open.hidden = !opening; el.top.hidden = opening;
    el.time.hidden = opening || scene === 'evidence';
    el.back.hidden = scene !== 'rider'; $('h1', el.title).hidden = scene === 'rider';
    el.nav.hidden = scene === 'rider'; el.cmp.hidden = !evening;
    $('.sh-one', el.time).hidden = !evening || cmp; $('.sh-both', el.time).hidden = !cmp;
    el.divide.hidden = !cmp || opening; el.result.hidden = !cmp;
    for (const b of el.nav.querySelectorAll('[data-scene]')) b.setAttribute('aria-pressed', b.dataset.scene === scene);
    for (const b of el.menu.querySelectorAll('[data-rule]')) b.setAttribute('aria-pressed', b.dataset.rule === st.compare);
    if (!evening) { menu(false); el.hint.hidden = true; }
    placeDivider(); insets();
  }

  function placeDivider() {
    if (el.divide.hidden) return;
    const x = Math.round(st.wipe * innerWidth);
    el.divide.style.setProperty('--x', x + 'px');
    el.divide.style.setProperty('--end', Math.round(innerHeight - el.time.getBoundingClientRect().top) + 'px');
    el.divide.style.setProperty('--y', Math.round(el.time.getBoundingClientRect().top - 40) + 'px');
    el.handle.setAttribute('aria-valuenow', Math.round(st.wipe * 100));
    el.left.style.visibility = x - 44 < el.left.offsetWidth ? 'hidden' : '';
    el.right.style.visibility = innerWidth - x - 44 < el.right.offsetWidth ? 'hidden' : '';
  }

  // What the panels cover, including panels other files put in #ui. The camera centres in the rest.
  let insetKey = '';
  function insets() {
    const W = innerWidth, H = innerHeight, r = { left: 0, right: 0, top: 0, bottom: 0 };
    document.documentElement.style.setProperty('--time-h', (el.time.hidden ? 0 : H - el.time.getBoundingClientRect().top) + 'px');
    document.documentElement.style.setProperty('--top-h', (el.top.hidden ? 0 : el.top.getBoundingClientRect().bottom) + 'px');
    if (!opening) for (const p of document.querySelectorAll('#ui .glass, #ui .ev')) {
      if (p.closest('.sh-menu,.sh-divide,.sh-hint,.sh-dialog,[hidden]')) continue;
      const b = p.getBoundingClientRect();
      if (b.width < 60 || b.height < 30 || b.bottom <= 0 || b.top >= H || b.left >= W || b.right <= 0) continue;
      const wide = b.width > W * .85, low = b.top > H * .5, high = b.bottom < H * .3;
      if (p === el.time || (wide && b.bottom > H * .75)) r.bottom = Math.max(r.bottom, H - b.top);
      else if (high) r.top = Math.max(r.top, b.bottom);
      else if (low && b.height < H * .25) r.bottom = Math.max(r.bottom, H - b.top);
      else if (b.left + b.width / 2 > W / 2) r.right = Math.max(r.right, W - b.left);
      else r.left = Math.max(r.left, b.right);
    }
    r.bottom = Math.min(r.bottom, H * .7);
    const key = Object.values(r).map(Math.round).join();
    if (key !== insetKey) { insetKey = key; LAB.map.setInsets(r); }
  }

  function menu(open) {
    if (el.menu.hidden === !open) return;
    el.menu.hidden = !open; el.cmp.setAttribute('aria-expanded', open);
    if (open) (el.menu.querySelector('[aria-pressed=true]') || el.menu.querySelector('button')).focus({ preventScroll: true });
  }

  let hintTimer;
  function hint() {
    hinted = true;
    try { if (localStorage.getItem('lab-hint')) return; localStorage.setItem('lab-hint', '1'); } catch {}
    el.hint.hidden = false; el.hint.style.bottom = innerHeight - el.time.getBoundingClientRect().top + 12 + 'px';
    clearTimeout(hintTimer); hintTimer = setTimeout(() => { el.hint.hidden = true; }, 9000);
  }

  // Playing: the clock is simulated time, so a slow frame costs smoothness and never accuracy.
  let last = 0, looping = false;
  function tick(now) {
    if (!st.playing) { looping = false; return; }
    const dt = Math.min(.1, (now - last) / 1000); last = now;
    if (dt > 0 && !dragging) {
      const t = Math.min(LAB.T_END, st.t + dt * st.speed);
      S.set(t >= LAB.T_END ? { t, playing: false } : { t });
    }
    requestAnimationFrame(tick);
  }
  function toggle() { S.set(st.playing ? { playing: false } : { playing: true, ...(st.t >= LAB.T_END ? { t: LAB.T_START } : {}) }); }
  function showPlaying() {
    el.play.innerHTML = st.playing ? PAUSE : PLAY; el.play.setAttribute('aria-label', st.playing ? 'Pause' : 'Play');
    el.time.classList.toggle('paused', !st.playing);
    if (st.playing && !looping) { looping = true; last = performance.now(); requestAnimationFrame(tick); }
    speak();
  }

  let speakTimer;
  function speak() {
    clearTimeout(speakTimer);
    if (st.playing || opening || st.scene === 'rider') return;     // The rider view speaks for itself.
    speakTimer = setTimeout(() => {
      let s = `${LAB.clock(st.t)}. ${plural(at(base, 'waiting'), 'rider is', 'riders are')} waiting and ${LAB.fmt(at(base, 'missed'))} have been missed so far.`;
      if (st.scene === 'evening' && other) s += ' ' + $('p', el.result).textContent + '.';
      if (st.scene === 'evidence') s = 'Evidence from many simulated evenings.';
      text(el.live, s);
    }, 500);
  }

  // Deep links
  function readHash() {
    const q = new URLSearchParams(location.hash.slice(1)), p = {}, num = k => q.has(k) && isFinite(+q.get(k)) && q.get(k) !== '' ? +q.get(k) : null;
    const scene = q.get('scene');
    if (['evening', 'drivers', 'evidence', 'rider'].includes(scene)) p.scene = scene;
    const rider = num('rider');
    p.rider = rider !== null && Number.isInteger(rider) && rider >= 0 && rider < LAB.world.core.riderT.length ? rider : null;
    if (p.rider === null && p.scene === 'rider') p.scene = 'evening';
    if (p.rider !== null && !scene) p.scene = 'rider';
    if (num('t') !== null) p.t = clampT(num('t'));
    const c = q.get('compare'); p.compare = RULES[c] || /^plus10-\d+$/.test(c || '') ? c : null;
    if (num('wipe') !== null) p.wipe = Math.max(0, Math.min(1, num('wipe')));
    const z = num('zone'); p.drop = z !== null && LAB.world.zones[z] ? z : null;
    return p;
  }
  let hashTimer;
  function writeHash() {
    clearTimeout(hashTimer);
    if (opening) return;
    hashTimer = setTimeout(() => {
      const q = new URLSearchParams({ scene: st.scene });
      if (st.rider !== null && st.scene === 'rider') q.set('rider', st.rider);
      q.set('t', Math.round(st.t));
      if (st.compare) q.set('compare', st.compare);
      if (st.compare && Math.abs(st.wipe - .5) > .005) q.set('wipe', st.wipe.toFixed(2));
      if (st.drop !== null) q.set('zone', st.drop);
      try { history.replaceState(null, '', '#' + q); } catch {}
    }, st.playing ? 1000 : 300);
  }

  function go(scene) {
    if (scene === st.scene) return;
    S.set({ scene, ...(scene !== 'rider' ? { rider: null } : {}), ...(scene === 'evidence' ? { playing: false } : {}) });
  }
  let lastScene = 'evening';
  function onScene() {
    // The comparison belongs to the evening. Set it aside in views that use the map differently, and put it back after.
    if (lastScene === 'evening' && (st.scene === 'drivers' || st.scene === 'evidence')) { stash = RULES[st.compare] ? st.compare : null; if (stash) S.set({ compare: null }); }
    if (st.scene === 'evening' && lastScene !== 'evening') {
      if (stash) S.set({ compare: stash }); else if (st.compare && !RULES[st.compare]) S.set({ compare: null });
      stash = null;
    }
    lastScene = st.scene;
    if (outcomes) { if (st.scene === 'evening') showOutcomes(); else { outcomes = false; showKey(); LAB.map.outcomes(null); } }
    layout(); drawTrack(); speak();
  }

  let dragging = false;
  function wire() {
    el.nav.addEventListener('click', e => { const b = e.target.closest('[data-scene]'); if (b) go(b.dataset.scene); });
    el.back.onclick = () => climb();
    el.cmp.onclick = () => menu(el.menu.hidden);
    el.menu.addEventListener('click', e => {
      const b = e.target.closest('[data-rule]'); if (!b) return;
      S.set({ compare: b.dataset.rule }); menu(false); el.cmp.focus();
    });
    addEventListener('pointerdown', e => { if (!el.menu.hidden && !el.menu.contains(e.target) && !el.cmp.contains(e.target)) menu(false); }, true);
    el.stop.onclick = () => { S.set({ compare: null }); el.cmp.focus(); };
    el.who.onclick = () => { outcomes = !outcomes; showKey(); if (outcomes) showOutcomes(); else LAB.map.outcomes(null); };
    for (const b of el.root.querySelectorAll('.sh-about')) b.onclick = () => el.dialog.showModal();
    $('button', el.dialog).onclick = () => el.dialog.close();
    el.dialog.onclick = e => { if (e.target === el.dialog) { const b = el.dialog.getBoundingClientRect(); if (e.clientX < b.left || e.clientX > b.right || e.clientY < b.top || e.clientY > b.bottom) el.dialog.close(); } };
    el.play.onclick = toggle;
    $('.sh-speed', el.time).onclick = e => { const b = e.target.closest('[data-speed]'); if (b) S.set({ speed: +b.dataset.speed }); };

    // Scrub
    const track = el.track, xOf = e => e.clientX - track.getBoundingClientRect().left;
    const tip = e => {
      const t = size.T(xOf(e)), x = size.X(t);
      size.ghost.removeAttribute('hidden'); size.ghost.setAttribute('transform', `translate(${x} 0)`);
      el.tip.hidden = false;
      el.tip.innerHTML = `<b>${LAB.clock(t)}</b><span><b>${LAB.fmt(at(base, 'waiting', t))}</b> waiting</span><span><b>${LAB.fmt(at(base, 'missed', t))}</b> missed</span>` + (other && st.scene === 'evening' ? `<span><b>${LAB.fmt(at(other, 'missed', t))}</b> ${ruleOf(otherName).side.toLowerCase()}</span>` : '');
      const half = el.tip.offsetWidth / 2;
      el.tip.style.left = Math.max(half, Math.min(size.w - half, x)) + 'px';
    };
    const untip = () => { el.tip.hidden = true; size.ghost?.setAttribute('hidden', ''); };
    track.addEventListener('pointerdown', e => {
      if (e.button) return;
      dragging = true; track.setPointerCapture(e.pointerId); track.focus({ preventScroll: true }); untip();
      S.set({ t: size.T(xOf(e)) });
    });
    track.addEventListener('pointermove', e => { if (dragging) S.set({ t: size.T(xOf(e)) }); else if (e.pointerType === 'mouse') tip(e); });
    for (const k of ['pointerup', 'pointercancel', 'lostpointercapture']) track.addEventListener(k, () => { dragging = false; last = performance.now(); speak(); });
    track.addEventListener('pointerleave', untip);
    track.addEventListener('keydown', e => {
      const step = e.shiftKey ? 60 : STEP, to = { ArrowRight: st.t + step, ArrowUp: st.t + step, ArrowLeft: st.t - step, ArrowDown: st.t - step, PageUp: st.t + 600, PageDown: st.t - 600, Home: LAB.T_START, End: LAB.T_END }[e.key];
      if (to === undefined) return;
      e.preventDefault(); S.set({ t: clampT(Math.round(to / STEP) * STEP) }); speak();
    });

    // Divider
    let grip = null;
    el.handle.addEventListener('pointerdown', e => { grip = e.clientX - st.wipe * innerWidth; el.handle.setPointerCapture(e.pointerId); });
    el.handle.addEventListener('pointermove', e => { if (grip !== null) S.set({ wipe: Math.max(.03, Math.min(.97, (e.clientX - grip) / innerWidth)) }); });
    for (const k of ['pointerup', 'pointercancel']) el.handle.addEventListener(k, () => { grip = null; });
    el.handle.addEventListener('keydown', e => {
      const s = e.shiftKey ? .1 : .02, to = { ArrowRight: st.wipe + s, ArrowUp: st.wipe + s, ArrowLeft: st.wipe - s, ArrowDown: st.wipe - s, Home: .03, End: .97 }[e.key];
      if (to === undefined) return;
      e.preventDefault(); S.set({ wipe: Math.max(.03, Math.min(.97, to)) });
    });

    addEventListener('keydown', e => {
      if (e.defaultPrevented || el.dialog.open || e.metaKey || e.ctrlKey || e.altKey) return;
      if (e.key === ' ' && !opening && st.scene !== 'evidence' && !e.target.closest?.('button,a,input,select,textarea,summary,[contenteditable]')) { e.preventDefault(); toggle(); }
      else if (e.key === 'Escape') { e.preventDefault(); if (opening) start(false); else climb(); }
    });
    addEventListener('hashchange', () => { if (opening) start(false); S.set(readHash()); });
    addEventListener('resize', () => { drawTrack(); layout(); });
    const ro = new ResizeObserver(() => { if (Math.round(el.track.clientWidth) !== size.w) drawTrack(); placeDivider(); insets(); });
    ro.observe(el.time); ro.observe(el.top);
    let queued = 0;
    const later = () => { if (!queued) queued = setTimeout(() => { queued = 0; insets(); }, 60); };
    new MutationObserver(m => { if (m.some(x => !el.root.contains(x.target))) { later(); setTimeout(insets, 480); } })
      .observe(document.getElementById('ui'), { subtree: true, childList: true, attributes: true, attributeFilter: ['hidden', 'class', 'open'] });
  }

  function climb() {
    if (!el.menu.hidden) { menu(false); el.cmp.focus(); }
    else if (st.scene !== 'evening') go('evening');
    else if (st.compare) S.set({ compare: null });
  }

  async function start(play) {
    if (!opening) return;
    opening = false; layout(); drawTrack(); el.play.focus({ preventScroll: true });
    try { await LAB.map.home(LAB.reduced() ? 0 : 2600); } catch {}
    if (play && st.scene === 'evening') S.set({ playing: true });
    writeHash();
  }

  async function init() {
    base = await LAB.world.get('split');
    base.way = onTheWay(base);
    build();
    text($('.sh-lost', el.open), LAB.fmt(at(base, 'missed', LAB.T_END)));
    opening = !location.hash.slice(1);
    wire();
    S.on(['t'], () => { showTime(); writeHash(); if (!st.playing) speak(); });
    S.on(['playing'], showPlaying);
    S.on(['speed'], showSpeed);
    S.on(['compare', 'world'], setOther);
    S.on(['wipe'], placeDivider);
    S.on(['scene'], onScene);
    S.on(['rider'], () => { el.hint.hidden = true; });
    S.on(['scene', 'rider', 'compare', 'wipe', 'drop', 'playing'], writeHash);
    showSpeed(); layout(); drawTrack(); showPlaying();
    if (opening) { LAB.map.harbor(0); $('.btn', el.open).onclick = () => start(true); $('.btn', el.open).focus({ preventScroll: true }); }
    else { hinted = true; LAB.map.home(0); }
    // Views register their own listeners after this one, so a deep link waits until every part has started.
    if (!opening) { const p = readHash(); lastScene = p.scene || 'evening'; const go = () => document.body.dataset.ready ? S.set(p) : setTimeout(go, 10); go(); }
  }
  function showSpeed() { for (const b of el.time.querySelectorAll('[data-speed]')) b.setAttribute('aria-pressed', +b.dataset.speed === st.speed); }

  LAB.shell = { init, go, climb, insets: () => insets() };
})();
