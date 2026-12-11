// Service worker: prima prova la rete (così vedi sempre l'ultima versione), se non c'è usa la copia salvata.
const CACHE='guerrieri-v2';
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{
  const req=e.request; if(req.method!=='GET'||!req.url.startsWith(self.location.origin))return;
  e.respondWith(fetch(req,{cache:'no-cache'}).then(res=>{const copy=res.clone(); caches.open(CACHE).then(c=>c.put(req,copy)); return res;})
    .catch(()=>caches.match(req).then(r=>r||caches.match('./index.html'))));
});
