// Simulatore di bilanciamento: carica il codice VERO del gioco (index.html) senza grafica
// e fa giocare migliaia di battaglie. Uso: node tools/sim.js [torneo|campagna|tutto]
const fs=require('fs'), vm=require('vm'), path=require('path');
const html=fs.readFileSync(path.join(__dirname,'..','index.html'),'utf8');
const code=html.split('<script>')[1].split('</script>')[0];

// --- finto browser: ogni oggetto/elemento accetta qualsiasi chiamata e non fa nulla ---
const fake=()=>{const f=function(){return fake();}; return new Proxy(f,{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k==='length'?0:k in t?t[k]:fake(),set:()=>true,apply:()=>fake()});};
const store={};
const ctx={console,Math,JSON,Date,Promise,Object,Array,Number,String,Set,Map,Symbol,parseInt,parseFloat,isNaN,Infinity,
  setTimeout:()=>0,clearTimeout:()=>{},setInterval:()=>0,clearInterval:()=>{},requestAnimationFrame:()=>0,
  performance:{now:()=>Date.now()},localStorage:{getItem:k=>store[k]||null,setItem:(k,v)=>store[k]=String(v),removeItem:k=>delete store[k]},
  document:fake(),navigator:{vibrate:()=>{}},location:{hash:'',protocol:'file:',reload:()=>{}},
  Image:function(){return fake();},Audio:function(){return fake();},confirm:()=>true,alert:()=>{},getComputedStyle:()=>fake(),devicePixelRatio:1,innerWidth:1000,innerHeight:900};
ctx.window=ctx; ctx.addEventListener=()=>{}; ctx.self=ctx;
ctx.SIM_PROVA=true; ctx.SIM_NUOVI=!!process.env.NUOVI; vm.createContext(ctx); // contrattacco sempre attivo (gioco ufficiale)
vm.runInContext(code,ctx); ctx.ROSTER=vm.runInContext("ROSTER",ctx);

// --- logica di battaglia senza animazioni (stesse formule del gioco) ---
vm.runInContext(String.raw`
const OUT_ATT=[[1.5,.28],[1,.52],[.5,.20]];   // giocatore medio con la spada: critico / normale / debole
const OUT_BLK=[[.25,.25],[.6,.50],[1,.25]];   // giocatore medio con lo scudo
const roll=t=>{let x=Math.random();for(const [v,p] of t){if((x-=p)<0)return v;}return t[t.length-1][0];};
const SIMV=new Proxy({onSwap:f=>onEnter(f)},{get:(o,k)=>k in o?o[k]:()=>null});
function simAct(actor,m,mult,block){
  actStart(actor); const ret=simAct0(actor,m,mult,block)||{}; actEnd(actor); return ret;
}
function simAct0(actor,m,mult,block){
  const mi=actor.d.moves.indexOf(m);
  const foes=actor.side==='A'?B.enemies:B.allies, friends=actor.side==='A'?B.allies:B.enemies;
  const target=act(actor.side==='A'?'E':'A');
  const hitOne=(t,mod=1,o={})=>t.hp>0?resolveHit(actor,t,m,mult,block,mod,o).dmg:0;
  const extras=d=>{
    if(m.k==='stun'&&target.hp>0&&mult>=1&&block>=1&&!hasP(target,'bodhidharma'))target.stun=1;
    if(m.k==='drain'){actor.hp=Math.min(actor.maxHp,actor.hp+Math.round(d*.6));}
    if(m.k==='burn'&&target.hp>0&&!hasP(target,'bodhidharma')){target.burn=3;target.burnDmg=Math.max(1,Math.round(effSpc(actor)*.35*(mult>=1.5?1.5:1)*block));}
    if(d>0&&target.hp>0&&hasP(actor,'attila')&&mi===0&&!target.burn&&!hasP(target,'bodhidharma')&&Math.random()<.25){target.burn=3;target.burnDmg=Math.max(1,Math.round(effAtk(actor)*.3));}
    if(d>0&&target.hp>0&&hasP(actor,'freydis')&&mi>0&&!target.stun&&!hasP(target,'bodhidharma')&&Math.random()<.25)target.stun=1;
    actor.firstDone=true;};
  if(m.u&&UNIQ[m.u]){ const A=uniqueApi(actor,target,m,mult,block,hitOne,SIMV); const g=UNIQ[m.u].run(A); let r=g.next(); while(!r.done)r=g.next(); actor.firstDone=true; return r.value; }
  if(['heal','shield','rage'].includes(m.k)){ actor.firstDone=true;
    if(m.k==='heal'){const hb=hasP(actor,'hatshepsut')?1.2:1;alive(friends).forEach(f=>{f.hp=Math.min(f.maxHp,f.hp+Math.round(effSpc(actor)*m.p*mult*hb));if(hb>1)f.burn=0;});}
    else if(m.k==='shield')actor.shield={1.5:.25,1:.45,.5:.65}[mult]||.45; else actor.rage=mult>=1.5?5:4;
  } else if(m.k==='all'){ hitOne(target,1.5); alive(foes).filter(f=>f!==target).forEach(f=>hitOne(f,.5)); actor.firstDone=true; }
  else if(m.k==='combo'){ for(let i=0;i<3&&target.hp>0;i++)hitOne(target); actor.firstDone=true; }
  else { const d=hitOne(target); extras(d); if(hasP(actor,'musashi')&&mi===0&&target.hp>0&&Math.random()<.2)hitOne(target); }
}
function trySwitch(side){
  const team=side==='A'?B.allies:B.enemies, key=side==='A'?'a':'e', me=act(side), foe=act(side==='A'?'E':'A');
  if(me.chained>0)return false;
  if(!(BEATS[foe.d.type]===me.d.type&&Math.random()<.35))return false;
  const nx=bestNext(side); if(nx===undefined||BEATS[team[nx].d.type]!==foe.d.type)return false;
  if(hasP(me,'artemisia')&&me.hp<me.maxHp)me.hp=Math.min(me.maxHp,me.hp+Math.round(me.maxHp*.3));
  B[key]=nx; onEnter(team[nx]); return true;
}
function chooseMoveSim(actor,ai){
  const sp=enemySpecials(actor,0);
  return sp.length&&Math.random()<(ai?.7:.8)?pick(sp):0;
}
function replaceKO(){
  for(const side of ['A','E']){ const team=side==='A'?B.allies:B.enemies, key=side==='A'?'a':'e';
    if(team[B[key]].hp<=0){ const i=team.findIndex(f=>f.hp>0); if(i>=0){B[key]=i; onEnter(team[i]);} } }
}
const over=()=>!alive(B.allies).length?'E':!alive(B.enemies).length?'A':null;
// mode 'campagna': A = giocatore (spada e scudo), E = IA del gioco. mode 'sim': entrambi giocatori medi
function simBattle(mode){
  onEnter(act('A')); onEnter(act('E'));
  const a0=act('A'), e0=act('E');
  let side=(mode==='campagna'?S.cleared>0:true)&&!hasP(a0,'gengis')&&(hasP(e0,'gengis')||e0.d.st.spd>a0.d.st.spd)?'E':'A';
  if(mode==='sim'&&a0.d.st.spd===e0.d.st.spd&&Math.random()<.5)side='E';
  let extra=false;
  for(let r=0;r<300;r++){
    const team=side==='A'?B.allies:B.enemies;
    if(!extra){ team.forEach(f=>f.cd=f.cd.map(c=>Math.max(0,c-1))); statusTick(side);
    for(const f of team){ if(f.hp<=0)continue; if(f.rage>0)f.rage--; if(hasP(f,'bodhidharma'))f.burn=0;
      if(hasP(f,'ramses')&&f===act(side)&&f.hp<f.maxHp)f.hp=Math.min(f.maxHp,f.hp+Math.round(f.maxHp*.02));
      if(f.burn>0){f.burn--;f.hp=Math.max(0,f.hp-f.burnDmg); if(f.poison){f.burnDmg=Math.round(f.burnDmg*1.4); if(f.burn<=0)f.poison=0;}} } }
    extra=false;
    replaceKO(); let w=over(); if(w)return w;
    const actor=act(side);
    if(actor.stun>0)actor.stun=0;
    else if(trySwitch(side)){}
    else{
      const ai=(mode==='campagna'&&side==='E');
      const mi=chooseMoveSim(actor,ai), m=actor.d.moves[mi];
      let mult, block=1;
      if(mode==='campagna'&&side==='E'){ mult=(actor.nextCrit||Math.random()<luckChance(actor)*.6)?critMult(actor):1; if(!['heal','shield','rage'].includes(m.k))block=roll(OUT_BLK); }
      else if(mode==='campagna'){ let o=roll(OUT_ATT); if(o===1&&Math.random()<luckChance(actor))o=1.5; if(actor.nextCrit)o=1.5; mult=o===1.5?critMult(actor):o; }
      else { let o=roll(OUT_ATT); if(o===1&&Math.random()<luckChance(actor))o=1.5; if(actor.nextCrit)o=1.5; mult=o===1.5?critMult(actor):o; if(!['heal','shield','rage'].includes(m.k))block=roll(OUT_BLK); }
      actor.nextCrit=false;
      const ex=simAct(actor,m,mult,block);
      if(SIM_PROVA&&mode==='campagna'&&side==='E'&&block===.25){addGuard(actor,15); const me=act('A'); if(me.hp>0&&actor.hp>0&&actor===act('E')){replaceKO(); simAct(me,me.d.moves[0],dangerMove(actor,m,mi)?1.2:.7,1);}}
      if(m.cd)actor.cd[mi]=m.cd+1-(hasP(actor,'takeko')?1:0);
      replaceKO(); w=over(); if(w)return w;
      if(ex.extra&&actor.hp>0&&actor===act(side)){extra=true; continue;}
    }
    side=side==='A'?'E':'A';
  }
  return 'pari';
}
function teamFight(ta,tb,lvl){ B={n:1,allies:ta.map(i=>makeFighter(i,lvl,'A')),enemies:tb.map(i=>makeFighter(i,lvl,'E')),a:0,e:0}; return simBattle('sim'); }
function duel(a,b,lvl){ B={n:1,allies:[makeFighter(a,lvl,'A')],enemies:[makeFighter(b,lvl,'E')],a:0,e:0}; return simBattle('sim'); }
`,ctx);

// --- TORNEO: ogni guerriero contro ogni altro, a parità di livello ---
function torneo(N=80,lvl=5){
  const ids=ctx.ROSTER.map(d=>d.id), res={};
  ids.forEach(i=>res[i]={w:0,g:0});
  for(const a of ids)for(const b of ids){ if(a===b)continue;
    for(let k=0;k<N;k++){ const r=vm.runInContext(`duel('${a}','${b}',${lvl})`,ctx); res[a].g++; res[b].g++; if(r==='A')res[a].w++; else if(r==='E')res[b].w++; else {res[a].w+=.5;res[b].w+=.5;} } }
  const rows=ids.map(i=>{const d=ctx.ROSTER.find(x=>x.id===i);return {id:i,role:d.role,el:d.type,wr:res[i].w/res[i].g};}).sort((x,y)=>y.wr-x.wr);
  console.log(`\n=== TORNEO 1 contro 1 (livello ${lvl}, ${N} partite per coppia e lato) ===`);
  rows.forEach(r=>console.log(`${(r.wr*100).toFixed(1).padStart(5)}%  ${r.id.padEnd(13)} ${r.role} ${r.el}`));
  const byRole={}; rows.forEach(r=>{(byRole[r.role]=byRole[r.role]||[]).push(r.wr);});
  console.log('per ruolo:',Object.entries(byRole).map(([k,v])=>k+' '+(v.reduce((a,b)=>a+b,0)/v.length*100).toFixed(1)+'%').join(' · '));
  return rows;
}
// --- UNO SOLO: un guerriero contro tutti gli altri (molto più veloce del torneo intero). Uso: node tools/sim.js solo <id> [N]
function solo(id,N=300,lvl=5){ let w=0,g=0;
  for(const b of ctx.ROSTER.map(d=>d.id)){ if(b===id)continue;
    for(let k=0;k<N;k++){ let r=vm.runInContext(`duel('${id}','${b}',${lvl})`,ctx); g++; w+=r==='A'?1:r==='E'?0:.5; r=vm.runInContext(`duel('${b}','${id}',${lvl})`,ctx); g++; w+=r==='E'?1:r==='A'?0:.5; } }
  console.log(`${id}: ${(w/g*100).toFixed(1)}% su ${g} duelli`); }
// --- TORNEO A SQUADRE: squadre di 3 a caso ---
function squadre(N=20000,lvl=5){
  const ids=ctx.ROSTER.map(d=>d.id), res={}; ids.forEach(i=>res[i]={w:0,g:0});
  const draw=()=>{const a=[...ids].sort(()=>Math.random()-.5);return [a.slice(0,3),a.slice(3,6)];};
  for(let k=0;k<N;k++){ const [ta,tb]=draw(); const r=vm.runInContext(`teamFight(${JSON.stringify(ta)},${JSON.stringify(tb)},${lvl})`,ctx);
    ta.forEach(i=>{res[i].g++; if(r==='A')res[i].w++; else if(r==='pari')res[i].w+=.5;}); tb.forEach(i=>{res[i].g++; if(r==='E')res[i].w++; else if(r==='pari')res[i].w+=.5;}); }
  const rows=ids.map(i=>{const d=ctx.ROSTER.find(x=>x.id===i);return {id:i,role:d.role,el:d.type,wr:res[i].w/res[i].g};}).sort((x,y)=>y.wr-x.wr);
  console.log(`\n=== TORNEO A SQUADRE 3 contro 3 (livello ${lvl}, ${N} battaglie) ===`);
  rows.forEach(r=>console.log(`${(r.wr*100).toFixed(1).padStart(5)}%  ${r.id.padEnd(13)} ${r.role} ${r.el}`));
  return rows;
}
// --- CAMPAGNA: dalla scelta del primo guerriero fino al boss finale ---
function campagna(runs=200){
  const NST=vm.runInContext('MAX_STAGE',ctx); const stages=Array.from({length:NST},()=>({tries:0,wins:0,lvl:0,team:0}));
  let done=0, battlesTot=0, stuckAt={}, finalOwned=0; const RR=[], R15=[];
  for(let r=0;r<runs;r++){
    const out=vm.runInContext(String.raw`(()=>{
      S={gold:120,stage:1,cleared:0,owned:{},team:[]}; ensureProgress();
      // inizio come nel gioco vero: l'eroe (popolo, elemento e arma a caso) + la capsula di bronzo in regalo
      const P=pick(POPOLI); S.hero={pop:P.id,tipo:HERO_BASE[P.id],el:pick(['WATER','FIRE','AIR','BOLT']),name:'Eroe',sex:'m',arma:pick(P.armi).id,items:[],elmo:'',skill:0,ult:0}; S.hero.base=S.hero.arma;
      S.owned[HERO_ID]={lvl:1,xp:0,grade:1,shards:0}; S.team=[HERO_ID]; heroSync(); grantWarrior(pickByRarity(CAPSULES[0].w).id);
      const log=[]; let battles=0;
      const shop=()=>{ // giocatore medio: bronzo finché ha pochi guerrieri, poi risparmia per argento e oro
        for(;;){ const own=Object.keys(S.owned).length, c=CAPSULES[own<8?0:own<22?1:2]; if(S.gold<c.cost)break; S.gold-=c.cost; grantWarrior(pickByRarity(c.w).id); }
        for(const [id,o] of Object.entries(S.owned)) while(o.grade<MAX_GRADE&&o.shards>=gradeCost(o.grade)){o.shards-=gradeCost(o.grade);o.grade++;}
        S.team=Object.keys(S.owned).sort((a,b)=>(S.owned[b].lvl*gradeMult(S.owned[b].grade))-(S.owned[a].lvl*gradeMult(S.owned[a].grade))).slice(0,3); };
      shop();
      for(let n=1;n<=MAX_STAGE;n++){ let tries=0;
        while(true){ tries++; battles++; if(tries>40)return {stuck:n,log,battles,owned:Object.keys(S.owned).length};
          startBattle(n); const lv=B.allies.reduce((a,f)=>a+f.lvl,0)/B.allies.length, tsz=B.allies.length;
          const w=simBattle('campagna');
          if(w==='A'){ const first=n>S.cleared; if(n===15&&!S.at15){const q={C:0,R:0,E:0,L:0}; Object.keys(S.owned).forEach(id=>q[byId(id).rar]++); S.at15=q;} S.gold+=Math.round((40+n*15+(B.boss?100:0))*(B.allies.some(f=>f.id==='barbanera')?1.25:1));
            S.team.forEach(id=>addXp(id,25+n*12)); if(first)S.cleared=n;
            if(B.boss&&first&&n%5===0){const miss=ROSTER.filter(x=>!S.owned[x.id]); grantWarrior((miss.length?pick(miss):pick(ROSTER)).id);}
            log.push({n,tries,lv,tsz}); shop(); break; }
          else { S.team.forEach(id=>addXp(id,10+n*4)); shop(); }
        } }
      const rr={C:0,R:0,E:0,L:0}; Object.keys(S.owned).forEach(id=>rr[byId(id).rar]++); return {stuck:0,log,battles,owned:Object.keys(S.owned).length,rr,at15:S.at15};
    })()`,ctx);
    battlesTot+=out.battles; finalOwned+=out.owned; if(out.rr){RR.push(out.rr); if(out.at15)R15.push(out.at15);}
    if(out.stuck)stuckAt[out.stuck]=(stuckAt[out.stuck]||0)+1; else done++;
    out.log.forEach(e=>{const s=stages[e.n-1]; s.tries+=e.tries; s.wins++; s.lvl+=e.lv; s.team+=e.tsz;});
  }
  console.log(`\n=== CAMPAGNA (${runs} partite simulate, giocatore medio) ===`);
  console.log(`completate: ${(done/runs*100).toFixed(0)}%   battaglie giocate in media: ${(battlesTot/runs).toFixed(1)}   guerrieri posseduti alla fine: ${(finalOwned/runs).toFixed(1)}`);
  if(Object.keys(stuckAt).length)console.log('bloccati alla battaglia:',JSON.stringify(stuckAt));
  const avg=(L,k)=>(L.reduce((a,o)=>a+o[k],0)/Math.max(1,L.length)).toFixed(1);
  console.log('rarità possedute dopo la battaglia 15: '+['C','R','E','L'].map(k=>k+' '+avg(R15,k)).join(' · ')+'   alla fine: '+['C','R','E','L'].map(k=>k+' '+avg(RR,k)).join(' · '));
  console.log('batt. | tentativi medi | % vittoria | livello medio squadra | guerrieri in squadra');
  stages.forEach((s,i)=>{ if(!s.wins)return; console.log(`${String(i+1).padStart(4)}${i%5===4?'B':' '} | ${(s.tries/s.wins).toFixed(2).padStart(6)} | ${(s.wins/s.tries*100).toFixed(0).padStart(4)}% | ${(s.lvl/s.wins).toFixed(1).padStart(5)} | ${(s.team/s.wins).toFixed(1)}`); });
}
// --- EROE: ogni tipologia del protagonista in squadra con 2 guerrieri a caso contro 3 a caso (50% = nella media) ---
function eroe(N=1500,lvl=5){
  const POP=vm.runInContext('POPOLI',ctx), ids=ctx.ROSTER.map(d=>d.id), rows=[];
  const draw=k=>[...ids].sort(()=>Math.random()-.5).slice(0,k);
  const ELS=['WATER','FIRE','AIR','BOLT'];
  for(const eq of [0,2]) for(const p of POP) for(const el of ELS){ const t=vm.runInContext(`tipoOf({pop:'${p.id}'})`,ctx);
    const O=vm.runInContext(`OGGETTI['${p.id}']`,ctx), arma=eq?O.find(o=>o[4]==='arma')[0]:p.armi[0].id, elmo=eq?O.find(o=>o[4]==='elmo')[0]:'';
    vm.runInContext(`S.hero={pop:'${p.id}',tipo:'${t.id}',el:'${el}',arma:'${arma}',elmo:'${elmo}',items:${JSON.stringify(eq?O.map(o=>o[0]):[])},skill:0,ult:0}; heroSync();`,ctx);
    let w=0; for(let k=0;k<N;k++){ const r=vm.runInContext(`teamFight(${JSON.stringify(['eroe',...draw(2)])},${JSON.stringify(draw(3))},${lvl})`,ctx); w+=r==='A'?1:r==='pari'?.5:0; }
    rows.push({eq,id:p.id+'.'+el,r:t.r,wr:w/N}); }
  for(const eq of [0,2]){ const R=rows.filter(x=>x.eq===eq).sort((a,b)=>b.wr-a.wr);
    console.log(`\n=== EROE ${eq?'con arma leggendaria ed elmo':'senza oggetti'} (squadra con l'eroe, livello ${lvl}, ${N} battaglie) ===`);
    R.forEach(x=>console.log(`${(x.wr*100).toFixed(1).padStart(5)}%  ${x.id.padEnd(22)} ${x.r}`));
    console.log('media: '+(R.reduce((a,x)=>a+x.wr,0)/R.length*100).toFixed(1)+'%'); }
}
const mode=process.argv[2]||'tutto';
if(mode==='torneo'||mode==='tutto')torneo(+process.argv[3]||60);
if(mode==='squadre'||mode==='tutto')squadre(+process.argv[3]||20000);
if(mode==='campagna'||mode==='tutto')campagna(+process.argv[3]||200);
if(mode==='solo')solo(process.argv[3],+process.argv[4]||300);
if(mode==='tutti')ctx.ROSTER.map(d=>d.id).forEach(i=>solo(i,+process.argv[3]||40)); // tutti i guerrieri, uno alla volta
if(mode==='eroe')eroe(+process.argv[3]||1500);
// --- BATTAGLIE STORICHE: quante volte vince un giocatore medio. Uso: node tools/sim.js storiche [N]
// Per ogni battaglia prova anche altre forze della tua squadra (am), per scegliere il valore giusto.
function storiche(N=1500){
  const L=vm.runInContext('STORICHE.map(b=>({id:b.id,am:b.am||1,em:b.em||1}))',ctx);
  console.log(`\n=== BATTAGLIE STORICHE (${N} partite; in colonna la forza della tua squadra) ===`);
  const KEY=process.env.KEY||"am";
  const AM=(process.env.AM||".8,.9,1,1.15,1.3,1.5,1.75,2").split(",").map(Number);
  console.log(' '.repeat(22)+AM.map(a=>String(a).padStart(6)).join(''));
  for(const b of L){ let attuale=0; const riga=AM.map(am=>{ let w=0;
      for(let k=0;k<N;k++){ const r=vm.runInContext(`(()=>{const b=Object.assign({},STORICHE.find(x=>x.id==='${b.id}'),{${KEY}:${am}}),t=storTeams(b); S.cleared=1; B={mode:'stor',n:0,allies:t.allies,enemies:t.enemies,a:0,e:0}; return simBattle('campagna');})()`,ctx); w+=r==='A'?1:0; }
      return (w/N*100).toFixed(0).padStart(5)+'%'; }).join('');
    console.log(b.id.padEnd(14)+('am '+b.am).padEnd(8)+riga); }
}
if(mode==='storiche')storiche(+process.argv[3]||1500);
// --- SPEDIZIONE: quante spedizioni arrivano in fondo e dove cadono le altre. Uso: node tools/sim.js spedizione [N]
// Squadre di 3 guerrieri a caso allo stesso livello; il giocatore sceglie Cura se la squadra è sotto metà vita, altrimenti un dono a caso.
function spedizione(N=300){
  console.log(`\n=== SPEDIZIONE (${N} spedizioni per riga) ===`);
  console.log('livello grado  vinte  tappa media   cadute alla tappa 1..8');
  for(const [lvl,rank] of [[3,1],[6,1],[10,1],[15,1],[20,1],[30,1],[10,3],[10,5],[20,5],[20,10],[30,10]]){
    let win=0, tot=0; const fall=Array(8).fill(0);
    for(let k=0;k<N;k++){ const step=vm.runInContext(`(()=>{ const ids=ROSTER.filter(d=>!d.emo&&!d.heroH).map(d=>d.id).sort(()=>Math.random()-.5).slice(0,3);
        S.owned={}; ids.forEach(i=>S.owned[i]={lvl:${lvl},xp:0,grade:1,shards:0}); S.team=ids; S.cleared=5;
        const sp={seed:Math.floor(Math.random()*100000),rank:${rank},step:0,team:ids,hp:{},boons:[],daily:false};
        while(sp.step<SPED_N){ B={mode:'sped',n:sp.step+1,allies:spedAllies(sp),enemies:spedEnemies(sp),a:0,e:0,sp:{def:Math.pow(.9,spedCount(sp,'corazza'))}};
          if(simBattle('campagna')!=='A')break;
          B.allies.forEach(f=>{ sp.hp[f.id]=f.hp>0?Math.max(.05,f.hp/f.maxHp):.25; }); sp.step++; if(sp.step>=SPED_N)break;
          const op=spedOptions(sp), med=ids.reduce((a,i)=>a+sp.hp[i],0)/ids.length, c=op.find(o=>o.id==='cura');
          const b=(c&&med<.5)?c:op.filter(o=>o.id!=='bottino')[Math.floor(Math.random()*op.filter(o=>o.id!=='bottino').length)]||op[0];
          sp.boons.push(b.id); if(b.id==='cura')ids.forEach(t=>{ sp.hp[t]=Math.min(1,sp.hp[t]+.5); }); }
        return sp.step; })()`,ctx); tot+=step; if(step>=8)win++; else fall[step]++; }
    console.log(String(lvl).padStart(5)+String(rank).padStart(7)+(win/N*100).toFixed(0).padStart(6)+'%'+(tot/N).toFixed(1).padStart(10)+'      '+fall.map(f=>(f/N*100).toFixed(0).padStart(4)+'%').join('')); }
}
if(mode==='spedizione')spedizione(+process.argv[3]||300);
