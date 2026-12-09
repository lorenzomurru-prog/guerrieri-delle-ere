// estrae i testi dei dati del gioco (nomi, mosse, passive...) in tools/i18n/it.json
const fs=require('fs'),vm=require('vm'),path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','..','index.html'),'utf8'); const code=html.split('<script>')[1].split('</script>')[0];
const fake=()=>{const f=function(){return fake();};return new Proxy(f,{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k==='length'?0:k in t?t[k]:fake(),set:()=>true,apply:()=>fake()});};
const store={};const ctx={console,Math,JSON,Date,Promise,Object,Array,Number,String,Set,Map,Symbol,parseInt,parseFloat,isNaN,Infinity,setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},requestAnimationFrame:()=>0,performance:{now:()=>Date.now()},localStorage:{getItem:k=>store[k]||null,setItem:(k,v)=>store[k]=String(v),removeItem:k=>delete store[k]},document:fake(),navigator:{vibrate:()=>{}},location:{hash:'',search:'',protocol:'file:',reload:()=>{}},Image:function(){return fake();},Audio:function(){return fake();},confirm:()=>true,alert:()=>{},getComputedStyle:()=>fake(),devicePixelRatio:1,innerWidth:1000,innerHeight:900};
ctx.window=ctx;ctx.addEventListener=()=>{};ctx.self=ctx;ctx.SIM_PROVA=true;vm.createContext(ctx);vm.runInContext(code,ctx);
const out=vm.runInContext(`({
 bios:Object.fromEntries([...ROSTER,...MONSTERS].map(d=>[d.id,d.bio])), heroes:Object.fromEntries([...ROSTER,...MONSTERS].map(d=>[d.id,{name:d.name,era:d.era,title:d.title||undefined,p:[d.passive.n,d.passive.d],moves:d.moves.map(m=>m.n),quote:QUOTES[d.id]||undefined}])),
 uniq:Object.fromEntries(Object.entries(UNIQ).map(([k,u])=>[k,[u.s,u.d]])),
 kind:KIND_TXT, roles:Object.fromEntries(Object.entries(ROLES).map(([k,r])=>[k,r.n])), types:Object.fromEntries(Object.entries(TYPES).map(([k,t])=>[k,t.name])),
 rarity:Object.fromEntries(Object.entries(RARITY).map(([k,r])=>[k,r.n])), chapters:CHAPTERS, worlds:WORLDS.map(w=>w.name), places:STAGE_GEO.map(g=>g[2]),
 weather:WEATHER.map(w=>w&&[w.n,w.d]), daily:DAILY_RULES.map(r=>[r.n,r.d]), ach:ACH.map(a=>a.t), coll:COLLEZIONI.map(c=>c.n),
 capsules:CAPSULES.map(c=>[c.n,c.d]), regions:REGIONS.map(r=>r.n), storia:STORIA, ere:ERE_TL.map(e=>[e[2],e[3]]), quizN:QUIZ.length
})`,ctx);
fs.writeFileSync(path.join(__dirname,'it.json'),JSON.stringify(out,null,1));
const words=JSON.stringify(out).split(/\s+/).length; console.log('parole circa',words, 'eroi',Object.keys(out.heroes).length,'uniq',Object.keys(out.uniq).length);
