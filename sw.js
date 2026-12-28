// Service worker.
// Pagina e traduzioni: prima la rete (così vedi sempre l'ultima versione), se non c'è usa la copia salvata.
// Immagini, suoni e animazioni (assets/): subito la copia salvata, senza aspettare la rete, e intanto la si aggiorna
// di nascosto per la prossima apertura. Così il gioco già aperto una volta parte veloce anche con poca rete.
// Effetti delle mosse: il gioco li chiede ogni volta con un numero diverso in fondo (?v=…) per farli ripartire da capo;
// qui si risponde sempre con l'unica copia salvata, senza riscaricarli a ogni colpo.
// Video d'apertura: il browser lo chiede a pezzi; se la copia intera è salvata i pezzi si tagliano da lì (funziona senza rete).
// Caratteri di Google: salvati alla prima apertura, poi sempre dalla copia.
const CACHE='guerrieri-v3';
// si cerca solo nella copia di questa versione: le copie delle versioni vecchie vengono cancellate, altrimenti
// il telefono continuerebbe a mostrare per sempre le immagini di allora
const hit1=req=>caches.open(CACHE).then(c=>c.match(req));
self.addEventListener('install',e=>self.skipWaiting());
// pulizia: via le copie delle versioni vecchie e i doppioni degli effetti salvati col numero in fondo
const tidy=()=>caches.open(CACHE).then(c=>c.keys().then(rs=>Promise.all(rs.filter(r=>/\/assets\/vfx\/[^?]+\?/.test(r.url)).map(r=>c.delete(r))))).catch(()=>{});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(tidy).then(()=>self.clients.claim())));
const save=(key,res)=>{ if(res&&(res.status===200||res.type==='opaque')){ const copy=res.clone(); caches.open(CACHE).then(c=>c.put(key,copy)).catch(()=>{}); } return res; };
// un pezzo del video tagliato dalla copia intera
const slice=(res,range)=>res.arrayBuffer().then(buf=>{ const m=/bytes=(\d*)-(\d*)/.exec(range)||[], tot=buf.byteLength; let a=m[1]?+m[1]:NaN, b=m[2]?+m[2]:NaN;
  if(isNaN(a)){ a=Math.max(0,tot-(b||0)); b=tot-1; } else if(isNaN(b)||b>=tot)b=tot-1;
  if(a>b||a>=tot)return new Response(null,{status:416,headers:{'Content-Range':`bytes */${tot}`}});
  return new Response(buf.slice(a,b+1),{status:206,statusText:'Partial Content',headers:{'Content-Type':res.headers.get('Content-Type')||'video/mp4','Content-Range':`bytes ${a}-${b}/${tot}`,'Content-Length':String(b-a+1),'Accept-Ranges':'bytes'}}); });
self.addEventListener('fetch',e=>{
  const req=e.request; if(req.method!=='GET')return;
  if(/^https:\/\/fonts\.(googleapis|gstatic)\.com\//.test(req.url)){ e.respondWith(hit1(req).then(hit=>hit||fetch(req).then(res=>save(req,res)))); return; }
  if(!req.url.startsWith(self.location.origin))return;
  const path=new URL(req.url).pathname;
  if(req.headers.has('range')){                            // i video: a pezzi dalla copia intera se c'è, altrimenti li gestisce il browser
    if(!path.includes('/assets/video/'))return;
    e.respondWith(hit1(req.url).then(hit=>hit?slice(hit,req.headers.get('range')):fetch(req)));
    return;
  }
  if(path.includes('/assets/')&&!path.includes('/assets/lang/')&&!path.endsWith('.json')){
    const fx=path.includes('/assets/vfx/')&&req.url.includes('?'), key=fx?req.url.split('?')[0]:req;
    e.respondWith(hit1(key).then(hit=>{
      if(hit&&fx)return hit;                               // effetto già salvato: nessuna richiesta alla rete
      const net=fetch(fx?key:req,{cache:'no-cache'}).then(res=>save(key,res));
      if(hit){ e.waitUntil(net.catch(()=>{})); return hit; }
      return net;
    }));
    return;
  }
  // pagina, traduzioni e dati: prima la rete; se manca, o se dopo 8 secondi non ha ancora risposto, la copia salvata
  const net=fetch(req,{cache:'no-cache'}).then(res=>save(req,res));
  const old=()=>hit1(req).then(r=>r||hit1(new URL('./',self.location).href)).then(r=>r||hit1(new URL('./index.html',self.location).href));
  e.respondWith(new Promise((ok,ko)=>{ let done=false;
    const t=setTimeout(()=>old().then(r=>{ if(r&&!done){ done=true; ok(r); } }),8000);
    net.then(r=>{ clearTimeout(t); if(!done){ done=true; ok(r); } },()=>{ clearTimeout(t); if(done)return; old().then(r=>{ done=true; r?ok(r):ko(new TypeError('senza rete')); }); }); }));
  e.waitUntil(net.catch(()=>{}));
});
