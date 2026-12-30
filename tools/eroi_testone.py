# Testa grande, come gli altri guerrieri del gioco: ingrandisce la testa dei disegni dell'eroe (punto fisso sul collo)
# e sposta di conseguenza gli strati di elmi e barbe.
# Ingresso: assets/originali_protagonisti/piccoli/*.webp (tools/eroi_install.py) e elmi_piccoli.json (tools/eroi_elmi.py)
# Uscita:   assets/eroi/<corpo>_<arma>.webp e assets/eroi/elmi.json
import json, glob, os
import numpy as np
from PIL import Image

S = 1.45  # quanto ingrandire la testa
B = 0.8   # quanto accorciare il corpo sotto il collo (gli altri guerrieri sono bassi e tozzi)
O = 'assets/originali_protagonisti'

def hsvmask(a, lo, hi):
    r, g, b = [a[..., i] / 255 for i in range(3)]
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn + 1e-6
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return (a[..., 3] > 128) & ((mx - mn) / (mx + 1e-6) > .35) & (mx > .25) & (h >= lo) & (h <= hi)

def dil(m, r):
    o = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r: o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o

def ero(m, r): return ~dil(~m, r)

def neck(a):
    """centro della testa (x) e collo (y): il collo è dove cominciano i vestiti azzurri sotto la testa"""
    al = a[..., 3] > 40; ys = np.where(al.any(1))[0]; y0, y1 = ys.min(), ys.max(); H = y1 - y0
    hair = hsvmask(a, 270, 345); Y = np.arange(a.shape[0])[:, None]
    hy, hx = np.where(hair & (Y < y0 + .3 * H)); cx = int(np.median(hx))
    cy = hsvmask(a, 160, 205); band = np.zeros_like(cy); band[:, max(0, cx - int(.12 * H)):cx + int(.12 * H)] = True
    yy = np.where((cy & band).any(1))[0]; ny = int(yy.min()) if len(yy) else int(y0 + .42 * H)
    ny = int(np.clip(ny, y0 + .33 * H, y0 + .48 * H))
    return cx, ny, H, hair

def baffi_mask(a):
    """baffi = capelli (magenta) nella parte bassa del viso, staccati dalla chioma; il pezzo più grande"""
    hair = hsvmask(a, 270, 345); al = a[..., 3] > 40; ys = np.where(al.any(1))[0]; FH = ys.max() - ys.min()
    hy, hx = np.where(hair); hy0 = hy.min(); hx0, hx1 = hx.min(), hx.max(); hw = hx1 - hx0
    box = np.zeros(hair.shape, bool); box[int(hy0 + .2 * FH):int(hy0 + .52 * FH), max(0, int(hx0 - .1 * hw)):int(hx1 + .1 * hw)] = True
    con = hair & ~box
    for _ in range(600):
        g = dil(con, 1) & hair
        if (g == con).all(): break
        con = g
    mus0 = hair & box & ~con; mus = ero(mus0, 3)  # staccati dalle ciocche vicine (attaccate con un filo sottile)
    lab = np.zeros(mus.shape, np.int32); best = (0, 0); k = 0
    for (py, px) in zip(*np.where(mus)):
        if lab[py, px]: continue
        k += 1; st = [(py, px)]; lab[py, px] = k; n = 0
        while st:
            cy, cx = st.pop(); n += 1
            for qy, qx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if mus[qy, qx] and not lab[qy, qx]: lab[qy, qx] = k; st.append((qy, qx))
        if n > best[1]: best = (k, n)
    return (dil(lab == best[0], 4) & mus0) if best[0] else mus & False

def rade(a):
    """toglie i baffi dal disegno: riempie con la pelle intorno (anche l'ombra che facevano)"""
    mus = baffi_mask(a)
    if not mus.any(): return a, mus
    a = a.copy(); mx0 = a[..., :3].max(-1); mn0 = a[..., :3].min(-1)
    pel = (a[..., 3] > 200) & (mx0 > 150) & (a[..., 0] >= a[..., 1]) & ((mx0 - mn0) / (mx0 + 1) < .6)  # pelle (non bocca, non capelli)
    R = dil(mus, 6) & (a[..., 3] > 200) & ((mx0 > 95) | dil(mus, 2))  # tutto intorno ai baffi tranne la bocca (molto scura)
    ys, xs = np.where(R); y0, y1, x0, x1 = ys.min() - 3, ys.max() + 4, xs.min() - 3, xs.max() + 4
    sub = a[y0:y1, x0:x1, :3]; rr = R[y0:y1, x0:x1]; c = a[y0:y1, x0:x1]
    mx = c[..., :3].max(-1); mn = c[..., :3].min(-1); r_, g_, b_ = c[..., 0], c[..., 1], c[..., 2]
    skin = ~rr & (c[..., 3] > 200) & (mx > 140) & (r_ >= g_) & (g_ >= b_ - 10) & ((mx - mn) / (mx + 1) < .6)
    sub[rr] = np.median(sub[skin], 0); W = (skin | rr).astype(np.float32)[..., None]
    for _ in range(1200):
        sw = sub * W
        num = np.roll(sw, 1, 0) + np.roll(sw, -1, 0) + np.roll(sw, 1, 1) + np.roll(sw, -1, 1)
        den = np.roll(W, 1, 0) + np.roll(W, -1, 0) + np.roll(W, 1, 1) + np.roll(W, -1, 1)
        sub[rr] = (num / np.maximum(den, 1e-3))[rr]
    a[y0:y1, x0:x1, :3] = sub; a[y0:y1, x0:x1, 3][rr] = 255
    return a, mus

RASATI = []  # (il vecchio celta coi baffi; il nuovo nasce già rasato)  # disegnati coi baffi, ma di base l'eroe parte senza: i baffi diventano uno strato a scelta

def comps(m):
    lab = np.zeros(m.shape, np.int32); k = 0; out = []
    for (py, px) in zip(*np.where(m)):
        if lab[py, px]: continue
        k += 1; st = [(py, px)]; lab[py, px] = k; pts = []
        while st:
            cy, cx = st.pop(); pts.append((cy, cx))
            for qy, qx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= qy < m.shape[0] and 0 <= qx < m.shape[1] and m[qy, qx] and not lab[qy, qx]: lab[qy, qx] = k; st.append((qy, qx))
        out.append(np.array(pts))
    return out

def arma_mask(a, x0, x1, rett=None):
    """arma accanto alla testa, indicata a mano: una fascia di colonne (ciò che lì non è capelli, pelle o vestito)
    oppure, con rett, rettangoli (y0, y1, x0, x1) in cui tutto ciò che non è capelli o vestito è arma"""
    cx, ny, H, hair = neck(a); h, w = a.shape[:2]; Y = np.arange(h)[:, None]; X = np.arange(w)[None, :]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = (r > 150) & (r - b > 40) & (r - b < 140) & (g > .55 * r) & (g < .86 * r) & (b > .35 * r)
    zona = (X >= x0) & (X <= x1)
    if rett:
        zona = np.zeros((h, w), bool); skin = skin & False
        for (ya, yb, xa, xb) in rett: zona[ya:yb, xa:xb + 1] = True
    c = (a[..., 3] > 40) & ~dil(hair, 1) & ~hsvmask(a, 160, 205) & ~skin & (Y < ny) & zona
    m = np.zeros_like(c)
    for pts in comps(c):
        if len(pts) > 60: m[pts[:, 0], pts[:, 1]] = True
    return dil(m, 2) & (a[..., 3] > 0) & ~hair & (Y < ny) & dil(zona, 2)

def bighead(a, front=True, armi=True, wm=None, tondo=False, ruota=0):
    cx, ny, H, hair = neck(a)
    # corpo più corto: tutto ciò che sta sotto il collo viene schiacciato in verticale
    im0 = Image.fromarray(a.astype(np.uint8), 'RGBA'); w, h = im0.size
    bot = im0.crop((0, ny, w, h)).resize((w, max(1, round((h - ny) * B))), Image.LANCZOS)
    n = Image.new('RGBA', (w, ny + bot.height)); n.paste(im0.crop((0, 0, w, ny)), (0, 0)); n.paste(bot, (0, ny))
    a = np.asarray(n).astype(np.float32).copy(); orig = a.copy()
    if wm is not None:
        # l'arma indicata a mano esce dal disegno: dove passava sopra capelli o viso il buco si riempie con i colori ai lati
        wm = wm[:a.shape[0]]; front = armi = False; cut = dil(wm, 2); h0 = hsvmask(a, 270, 345); hm = np.median(a[h0 & ~dil(cut, 4)][:, :3], 0)
        for y in np.where(cut.any(1))[0]:
            xs = np.where(cut[y])[0]; runs = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
            for rn in runs:
                l, r_ = rn[0] - 1, rn[-1] + 1
                l2, r2 = max(0, l - 4), min(a.shape[1] - 1, r_ + 4)  # colore preso un po' più in là: il bordo dell'arma è sfumato
                if l >= 0 and r_ < a.shape[1] and a[y, l, 3] > 128 and a[y, r_, 3] > 128:
                    if a[y, l2, 3] < 200: l2 = l
                    if a[y, r2, 3] < 200: r2 = r_
                    q = ((rn - l) / (r_ - l))[:, None]; a[y, rn] = a[y, l2] * (1 - q) + a[y, r2] * q; a[y, rn, 3] = 255
                    if tondo and h0[y, l2] and h0[y, r2]: a[y, rn, :3] = hm  # capelli ai due lati: tinta piena dei capelli, niente strisce pallide
                else: a[y, rn, 3] = 0
        if tondo:  # il ciuffo rimasto dietro la punta finiva con un taglio dritto: gli spigoli si arrotondano
            al_ = a[..., 3] > 128; zona = dil(cut, 14) & al_ & ~dil(ero(al_, 8), 8)
            a[..., 3][zona] = 0
    hair = hsvmask(a, 270, 345)
    h, w = a.shape[:2]; Y = np.arange(h)[:, None]
    X = np.arange(w)[None, :]; hy, hx = np.where(hair & (Y < ny))
    lo, hi = np.percentile(hx, 1) - .06 * H, np.percentile(hx, 99) + .06 * H  # la testa sta nelle colonne dei capelli: lance e aste accanto restano al loro posto
    reg = (a[..., 3] > 40) & (Y < ny + .03 * H) & (X >= lo) & (X <= hi)
    core = ero(reg, 7)  # aste e lame sottili restano fuori dalla testa
    seed = core & dil(hair & (Y < ny - .1 * H), 3)
    for _ in range(300):
        g = dil(seed, 2) & core
        if (g == seed).all(): break
        seed = g
    m = dil(seed, 6) & reg
    # un'arma che tocca i capelli finiva dentro la testa e veniva ingrandita a metà (lama doppia, asta spezzata):
    # ciò che sporge dalla sagoma dei capelli e non ha il colore della pelle non è testa
    hh = hair & m; hull = np.zeros_like(m)
    for y in np.where(hh.any(1))[0]:
        xs = np.where(hh[y])[0]; hull[y, max(0, xs.min() - 5):xs.max() + 6] = True
    ins = m & ~hair & hull & (Y < ny)
    if armi and ins.sum() > 200:
        skin = np.median(a[ins][:, :3], 0); rem = np.zeros_like(m)
        hx_ = np.where(hh.any(0))[0]; hull[:, hx_.min():hx_.max() + 1] |= (~hh.any(1)[:, None]) & (Y > ny - .15 * H)  # righe senza capelli in basso (mento, collo): vale tutta la larghezza della testa
        fuori = (a[..., 3] > 40) & ~m & ~hair & (Y < ny)  # roba sopra il collo che non è testa: un'arma continua lì
        for pts in comps(m & ~hair & ~hull):
            if len(pts) < 60 or len(pts) > .25 * m.sum(): continue
            c = np.zeros_like(m); c[pts[:, 0], pts[:, 1]] = True
            if (dil(c, 3) & fuori).sum() < 30: continue  # fermagli, nastri, orecchini: circondati dalla testa, restano testa
            if np.abs(np.median(a[pts[:, 0], pts[:, 1], :3], 0) - skin).max() > 45: rem |= c
        if rem.any():
            rem |= dil(rem, 8) & m & ~hair & (np.abs(a[..., :3] - skin).max(-1) > 45)
            m = m & ~rem
    thick = dil(core, 7)  # le parti "spesse" (testa, corpo); fuori restano lame, aste e corde
    fade = np.clip((ny + .03 * H - Y) / (.035 * H), 0, 1)  # attacco al collo breve: niente velature su trecce e pellicce
    # trecce e ciocche che scendono sotto il collo: vanno con la testa, intere (niente pezzi velati che galleggiano)
    hd = hair & m & (Y < ny)
    for _ in range(400):
        g = dil(hd, 2) & hair & (X >= lo) & (X <= hi)
        if (g == hd).all(): break
        hd = g
    hang = hd & (Y >= ny - .02 * H) & ~ero(dil(m & (Y < ny), 2), 1)  # solo la parte che pende fuori dal viso
    hang = hang & ~(dil(core & (Y >= ny), 1) & ~hair)
    if hang.any() and np.where(hang)[0].max() > ny + .3 * H: hang = hang & False  # trecce lunghissime: ingrandite si staccherebbero dal corpo
    mh = (m & (thick | hair)) | hang  # niente lame nel pezzo ingrandito
    fh = np.where(hang, 1, fade)
    head = a.copy(); head[..., 3] *= mh * fh
    er = ((m & thick & (fade >= 1)) | dil(hang, 1)).astype(np.float32)  # cosa togliere dal corpo: solo la testa piccola, piena, mai le armi
    big = Image.fromarray(head.astype(np.uint8), 'RGBA').resize((round(w * S), round(h * S)), Image.LANCZOS)
    P = int(max(.4 * H, (S - 1) * max(cx, w - cx), (S - 1) * ny) + 8)  # margine: la testa ingrandita non deve uscire dal foglio
    out = Image.new('RGBA', (w + 2 * P, h + 2 * P), (0, 0, 0, 0)); body = a.copy(); body[..., 3] *= 1 - er  # via la testa piccola (e ciò che la tocca), così niente doppioni
    out.paste(Image.fromarray(body.astype(np.uint8), 'RGBA'), (P, P))
    out.alpha_composite(big, (round(P + cx - cx * S), round(P + ny - ny * S)))
    if front:
        # l'arma accanto alla testa: la testa ingrandita la copriva o la spezzava. La ridisegno sopra, intera.
        # arma = pezzi sopra il collo che non sono testa, capelli o vestiti e che salgono ben oltre le spalle
        al = a[..., 3] > 40; sm = dil(mh | (er > 0), 3)
        W = al & (Y < ny) & ~sm & ~hair & ~hsvmask(a, 160, 205)
        keep = np.zeros(W.shape, bool)
        for pts in comps(W):
            if len(pts) > 150 and pts[:, 0].min() < ny - .2 * H: keep[pts[:, 0], pts[:, 1]] = True
        if keep.any():
            keep = dil(keep, 2) & (a[..., 3] > 0) & ~dil(mh, 1) & ~hair & (Y < ny + 2)
            wl = a.copy(); wl[..., 3] *= keep
            wi = Image.new('RGBA', out.size, (0, 0, 0, 0)); wi.paste(Image.fromarray(wl.astype(np.uint8), 'RGBA'), (P, P))
            # davanti alla testa solo se non finisce sul viso: sopra i capelli va bene, sopra occhi e guance no
            fc = head.copy(); fc[..., 3] *= ~hair
            fb = Image.new('RGBA', out.size, (0, 0, 0, 0)); fb.alpha_composite(Image.fromarray(fc.astype(np.uint8), 'RGBA').resize(big.size, Image.LANCZOS), (round(P + cx - cx * S), round(P + ny - ny * S)))
            sopra = ((np.asarray(fb)[..., 3] > 128) & (np.asarray(wi)[..., 3] > 128)).sum()
            if sopra < 120: out.alpha_composite(wi)
    if wm is not None:  # l'arma torna sopra, intera, dov'era
        wl = orig.copy(); wl[..., 3] *= wm
        wi = Image.new('RGBA', out.size, (0, 0, 0, 0)); wi.paste(Image.fromarray(wl.astype(np.uint8), 'RGBA'), (P, P))
        if ruota:  # l'arma si inclina verso l'esterno facendo perno dove passa all'altezza del collo (lì c'è la mano): così non finisce sul viso
            xs = np.where(wm[max(0, ny - 8):ny].any(0))[0]
            if len(xs): wi = wi.rotate(-ruota, resample=Image.BICUBIC, center=(P + float(xs.mean()), P + ny))
        out.alpha_composite(wi)
    x0, y0, x1, y1 = out.getbbox()
    x0, y0 = max(0, x0 - 4), max(0, y0 - 4)
    out = out.crop((x0, y0, min(out.width, x1 + 4), min(out.height, y1 + 4)))
    # punto (x,y) della testa sul disegno piccolo -> sul disegno grande
    return out, (cx, ny, P - x0, P - y0)

# corpi disegnati da Higgsfield già con la testa grande: niente ingrandimento, solo ritaglio
GIA_GRANDI = ['celti_m', 'celti_f']
def plain(a):
    im = Image.fromarray(a.astype(np.uint8), 'RGBA'); x0, y0, x1, y1 = im.getbbox()
    x0, y0 = max(0, x0 - 4), max(0, y0 - 4); im = im.crop((x0, y0, min(im.width, x1 + 4), min(im.height, y1 + 4)))
    return im, (0, 0, -x0, -y0)

OUT = os.environ.get('EROI_OUT', 'assets/eroi'); os.makedirs(OUT, exist_ok=True)
DIETRO = set(os.environ.get('EROI_DIETRO', '').split(','))  # disegni in cui l'arma resta dietro la testa (faretre, archi a tracolla)
# disegni su cui la correzione dell'arma (30/12/2026) peggiorava il risultato (mento tagliato, punta doppia): restano com'erano.
# Tutti gli altri che non sono cambiati non avevano l'arma vicino alla testa.
NO_ARMA = set('africani_m_arco greci_f_dory romani_m_arco romani_f_arco mongoli_m_arco mongoli_m_arco_fulmine'.split())
# per questi cinque l'arma è indicata a mano (colonne del disegno piccolo in cui sta, sopra il collo)
ARMA_ROT = {'romani_m_arco': 30}  # gradi: l'arco dritto finiva sulla guancia
ARMA_BOX = {'romani_m_arco': (328, 999), 'africani_m_arco': (0, 50), 'greci_f_dory': (0, 0, [(0, 105, 45, 100), (100, 400, 64, 116)]), 'romani_f_arco': (325, 999), 'mongoli_m_arco': (300, 999), 'mongoli_m_arco_fulmine': (300, 999)}
E = json.load(open(f'{O}/elmi_piccoli.json')); T = {}; SK = {}
for f in sorted(glob.glob(f'{O}/piccoli/*.webp')):
    k = os.path.basename(f)[:-5]
    a = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32).copy()
    a[..., 3][a[..., 3] < 24] = 0  # via la velatura quasi invisibile
    mx = a[..., :3].max(-1); mn = a[..., :3].min(-1); grey = (a[..., 3] < 120) & ((mx - mn) / (mx + 1) < .22)
    a[..., 3][grey] = 0  # alone grigio/biancastro squadrato attorno ad alcune armi magiche
    hh, ww = a.shape[:2]; yy, xx = np.mgrid[0:hh, 0:ww]; d = np.minimum(np.minimum(yy, hh - 1 - yy), np.minimum(xx, ww - 1 - xx))
    soft = a[..., 3] < 170; a[..., 3] = np.where(soft, a[..., 3] * np.clip(d / 28, 0, 1), a[..., 3])  # bagliori tagliati dal bordo del foglio: sfumati, niente rettangoli
    if any(k.startswith(r + '_') for r in RASATI): a, _ = rade(a)
    grande = any(k.startswith(g + '_') for g in GIA_GRANDI); SK[k] = 1 if grande else S
    im, t = plain(a) if grande else bighead(a, k not in DIETRO and k not in NO_ARMA, k not in NO_ARMA, arma_mask(a, *ARMA_BOX[k]) if k in ARMA_BOX else None, k in ARMA_BOX and len(ARMA_BOX[k]) > 2, ARMA_ROT.get(k, 0)); im.save(f'{OUT}/{k}.webp', quality=88, method=4); T[k] = t
out = {}
for body, items in E.items():
    for lid, boxes in items.items():
        for w, (x, y, bw, bh) in boxes.items():
            if f'{body}_{w}' not in T: continue
            cx, ny, ox, oy = T[f'{body}_{w}']
            s_ = SK[f'{body}_{w}']
            out.setdefault(body, {}).setdefault(lid, {})[w] = [round(cx + s_ * (x - cx) + ox, 1), round(ny + s_ * (y - ny) + oy, 1), round(bw * s_, 1), round(bh * s_, 1)]
json.dump(out, open(f'{OUT}/elmi.json', 'w'), separators=(',', ':'))
print(len(T), 'disegni con la testa grande')
