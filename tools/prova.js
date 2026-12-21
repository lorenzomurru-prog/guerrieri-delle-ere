// Percorso di prova fisso, da far girare nel browser dell'app prima di ogni pubblicazione (gioco muto, video saltato):
//   await (await fetch('tools/prova.js')).text().then(eval); JSON.stringify(await provaGioco())
// Ogni passo è «prima → tocco vero → dopo»: i tocchi passano dai pulsanti del gioco, lo stato non viene mai forzato.
// Alla fine va guardata anche una schermata intera della battaglia: i numeri da soli non bastano.
window.provaGioco = async function () {
  const rep = [], err = []; let fermo = false;
  const onErr = e => err.push(String(e.message || e.reason || e)); addEventListener('error', onErr); addEventListener('unhandledrejection', onErr);
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const until = async (fn, ms = 15000) => { const t = Date.now(); while (Date.now() - t < ms) { const v = fn(); if (v) return v; await sleep(150); } return null; };
  const vis = el => { if (!el) return false; const r = el.getBoundingClientRect(), s = getComputedStyle(el); return r.width > 4 && r.height > 4 && s.visibility !== 'hidden' && s.display !== 'none' && +s.opacity > .05; };
  const dentro = el => { const r = el.getBoundingClientRect(); return r.left >= -2 && r.top >= -2 && r.right <= innerWidth + 2 && r.bottom <= innerHeight + 2; };
  const centro = el => { const r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2; return x > 20 && x < innerWidth - 20 && y > 20 && y < innerHeight - 20; }; // il disegno ha un margine vuoto: conta il centro
  const passo = (nome, ok, nota = '') => { rep.push({ passo: nome, ok: !!ok, nota: String(nota) }); if (!ok) fermo = true; return !!ok; };
  // quanti punti non trasparenti ha il fotogramma mostrato da un'animazione (0 = guerriero invisibile)
  const pieno = async sp => { const u = (sp.style.backgroundImage.match(/url\("?(.*?)"?\)/) || [])[1]; if (!u) return 0; const im = new Image(); im.src = u; try { await im.decode(); } catch (e) { return 0; }
    const m = sp._m || {}, w = m.w || im.naturalWidth, h = m.h || im.naturalHeight, c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
    const d = x.getImageData(0, 0, w, h).data; let n = 0; for (let i = 3; i < d.length; i += 16) if (d[i] > 40) n++; return n; };
  try {
    S.audio = false; document.querySelectorAll('video').forEach(v => { v.muted = true; });
    // 1) schermata principale
    if (!document.querySelector('.c-map')) { home(); await sleep(500); } // la schermata del titolo ha il pulsante ma non le carte: si passa a quella principale
    passo('schermata principale', vis(await until(() => document.querySelector('.playbtn'), 6000)), 'pulsante GIOCA');
    // 2) salvataggio: versione e copia di riserva leggibile
    save(); let bak = null; try { bak = JSON.parse(localStorage.getItem(SAVE_BAK)); } catch (e) {}
    passo('salvataggio', S.v === SAVE_V && bak && Array.isArray(bak.team) && bak.team.length > 0, `versione ${S.v}, copia di riserva ${bak ? 'leggibile' : 'assente'}`);
    // 3) spedizione: la schermata si apre e torna indietro
    if (!fermo) { const c = document.querySelector('.c-sped'); if (c) c.click(); const ok = await until(() => [...document.querySelectorAll('button')].find(b => /Parti|Continua la spedizione/.test(b.textContent)) || document.querySelector('.sp-boon'), 4000);
      passo('spedizione', c && vis(ok), c ? '' : 'manca la carta nella schermata principale'); home(); await sleep(400); }
    // 4) battaglia: GIOCA, poi eroe e avversario si devono vedere davvero
    if (!fermo) { const prima = !!document.querySelector('.field2'); document.querySelector('.playbtn').click();
      const campo = await until(() => document.querySelector('.field2 #slotA .wimg') && typeof B !== 'undefined' && B && B.phase === 'player' && !B.busy, 30000);
      if (passo('la battaglia parte', !prima && campo, campo ? '' : 'dopo GIOCA non compare la battaglia entro 30 secondi')) {
        await sleep(4500); // il tempo perché le animazioni siano pronte
        for (const [nome, sel] of [['eroe visibile', '#slotA'], ['avversario visibile', '#slotE']]) { const slot = document.querySelector(sel), sp = slot && slot.querySelector('.spr'), img = slot && slot.querySelector('.wimg');
          const mostra = sp && vis(sp) && sp.style.backgroundImage ? sp : img, n = mostra === sp ? await pieno(sp) : (img && img.complete && img.naturalWidth > 2 ? 999 : 0);
          passo(nome, mostra && vis(mostra) && n > 200 && centro(img), `${mostra === sp ? 'animazione' : 'disegno fermo'}, punti pieni ${n}`); } } }
    // 5) una mossa vera: scelta, colpo, la vita dell'avversario deve scendere
    if (!fermo) { const e = B.enemies[B.e], hp0 = e.hp, m = document.querySelector('.skill.s0:not(:disabled)'); if (m) m.click();
      const mt = await until(() => document.querySelector('.meter-ov'), 5000); if (mt) { await sleep(500); mt.click(); }
      const giu = await until(() => e.hp < hp0 || B.enemies[B.e] !== e, 9000);
      passo('la mossa colpisce', m && giu, `vita avversario ${hp0} → ${e.hp}`);
      const tasti = [...document.querySelectorAll('.bbar button')].filter(b => !dentro(b)); passo('barra in alto dentro lo schermo', !tasti.length, tasti.map(b => b.textContent.trim()).join(', ')); }
  } catch (e) { passo('errore durante la prova', false, e && e.stack || e); }
  removeEventListener('error', onErr); removeEventListener('unhandledrejection', onErr);
  rep.push({ passo: 'nessun errore del gioco', ok: !err.length, nota: err.slice(0, 5).join(' | ') });
  return { tuttoBene: rep.every(r => r.ok), schermo: innerWidth + '×' + innerHeight, passi: rep };
};
