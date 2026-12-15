// Service worker.
// Pagina e traduzioni: prima la rete (così vedi sempre l'ultima versione), se non c'è usa la copia salvata.
// Immagini, suoni e animazioni (assets/): subito la copia salvata, senza aspettare la rete, e intanto la si aggiorna
// di nascosto per la prossima apertura. Così il gioco già aperto una volta parte veloce anche con poca rete.
const CACHE='guerrieri-v2';
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
const save=(req,res)=>{ if(res&&res.status===200){ const copy=res.clone(); caches.open(CACHE).then(c=>c.put(req,copy)).catch(()=>{}); } return res; };
self.addEventListener('fetch',e=>{
  const req=e.request; if(req.method!=='GET'||!req.url.startsWith(self.location.origin))return;
  if(req.headers.has('range'))return;                      // i video li gestisce il browser, a pezzi
  const path=new URL(req.url).pathname;
  if(path.includes('/assets/')&&!path.includes('/assets/lang/')&&!path.endsWith('.json')){
    e.respondWith(caches.match(req).then(hit=>{
      const net=fetch(req,{cache:'no-cache'}).then(res=>save(req,res));
      if(hit){ e.waitUntil(net.catch(()=>{})); return hit; }
      return net;
    }));
    return;
  }
  e.respondWith(fetch(req,{cache:'no-cache'}).then(res=>save(req,res))
    .catch(()=>caches.match(req).then(r=>r||caches.match('./index.html'))));
});
