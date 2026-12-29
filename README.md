# Warriors of the Ages · Guerrieri delle Ere

Gioco di battaglie a turni con più di 100 guerrieri della storia e delle leggende, in stile figurine in vinile.
Crei il tuo eroe, raduni una squadra e attraversi dieci mondi, dall'Europa all'Arena del Tempo.

- **Storia:** dieci mondi con mappa, boss e seconda difficoltà.
- **Battaglie storiche e leggendarie:** 17 scontri famosi da rivivere, dalle Termopili al Ragnarök.
- **Spedizione e Sfida del giorno:** percorsi a tappe e una prova nuova ogni giorno.
- **Lingue:** italiano, inglese, spagnolo.

Si gioca nel browser, anche da telefono: si può installare come app e, dopo la prima apertura, parte anche senza rete.

**Gioca:** https://lorenzomurru-prog.github.io/guerrieri-delle-ere/

## Per chi ci lavora

- `index.html` · il gioco (un solo file)
- `sw.js` · copia salvata sul telefono, per giocare senza rete
- `assets/` · immagini, animazioni, effetti, musica, lingue
- `tools/sim.js` · simulatore di bilanciamento: `node tools/sim.js tutto`
- `tools/prova.js` · prova automatica del gioco dal browser
- `tools/i18n/` · traduzioni: `python3 tools/i18n/build.py en es`
