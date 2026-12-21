const CACHE = 'ayar-journal-shell-v21';
const indexURL = new URL('index.html', self.location.href).href;
const assets = ['manifest.webmanifest?v=10', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'fund-quotes.json'];
async function hasAppShell(response) {
  return response.ok && (await response.clone().text()).includes('id="entry"');
}
self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const shell = await fetch(indexURL, {cache: 'reload'});
    if (!await hasAppShell(shell)) throw new Error('Invalid app shell');
    const cache = await caches.open(CACHE);
    await cache.addAll(assets.map(asset => new Request(new URL(asset, self.location.href), {cache: 'reload'})));
    await cache.put(indexURL, shell);
    await self.skipWaiting();
  })());
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('ayar-journal-shell-') && key !== CACHE).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || url.origin !== self.location.origin || ['gold-quotes.json','market-quotes.json'].some(name => url.pathname === new URL(name, indexURL).pathname)) return;
  const fundURL = new URL('fund-quotes.json', indexURL).href;
  if (url.pathname === new URL(fundURL).pathname) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      try {
        const response = await fetch(event.request);
        if (response.ok) {
          try { await cache.put(fundURL, response.clone()); } catch {}
          return response;
        }
      } catch {}
      return await cache.match(fundURL) || Response.error();
    })());
    return;
  }
  if (event.request.mode === 'navigate') {
    event.respondWith(fetch(event.request, {cache: 'no-store'}).then(async response => {
      if (response.status >= 500) throw new Error('Server temporarily unavailable');
      if (response.ok && (url.pathname === new URL(indexURL).pathname || url.pathname === new URL('./', indexURL).pathname)) {
        if (!await hasAppShell(response)) throw new Error('Invalid app shell');
        try { await (await caches.open(CACHE)).put(indexURL, response.clone()); } catch {}
      }
      return response;
    }).catch(async () => (await caches.open(CACHE)).match(indexURL) || Response.error()).then(response => response || Response.error()));
  } else {
    event.respondWith(caches.open(CACHE).then(async cache => (await cache.match(event.request)) || fetch(event.request)));
  }
});
