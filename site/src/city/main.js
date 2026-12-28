// Starts each part in order. Parts register themselves on LAB and expose init().
(async () => {
  await LAB.world.init();
  await LAB.map.init(document.getElementById('map'));
  for (const part of ['shell', 'rider', 'drivers', 'evidence']) await LAB[part].init();
  document.body.dataset.ready = 'true';
})().catch(e => {
  console.error(e);
  const p = document.createElement('p');
  p.textContent = 'The evening could not be loaded. ' + e.message;
  p.style.cssText = 'position:fixed;inset:auto 24px 24px;color:var(--ink)';
  document.body.append(p);
});
