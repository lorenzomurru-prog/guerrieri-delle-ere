# Elmi dell'eroe come strati sovrapponibili.
# Per ogni corpo (popolo_sesso) e ogni elmo:
#  1. allinea il disegno "con elmo" al corpo base usando i vestiti azzurri (non cambiano con l'elmo né con l'arma)
#  2. tiene solo i pixel cambiati attorno alla testa (zona dei capelli magenta) -> strato dell'elmo + maschera
#  3. allinea il corpo base a ogni variante d'arma e salva dove disegnare lo strato nei webp installati
# Stessa cosa per barba e baffi (tools/eroe_barbe_req.json, disegni in assets/originali_protagonisti/barbe/).
# Uscita: assets/eroi/elmi/<corpo>_<strato>.webp (strato), <corpo>_<strato>_m.webp (maschera), assets/originali_protagonisti/elmi_piccoli.json
# (posizioni sui disegni con la testa normale: tools/eroi_testone.py le porta su quelli con la testa grande)
import json, os
import numpy as np
from PIL import Image

O = 'assets/originali_protagonisti'
v = json.load(open('tools/protagonisti_varianti.json'))
ogg = json.load(open('tools/eroe_oggetti.json'))
barbe = json.load(open('tools/eroe_barbe_req.json'))
os.makedirs('assets/eroi/elmi', exist_ok=True)

Z, P = 1280, 128  # si lavora su una tela 1280 con l'immagine 1024 al centro: l'elmo può sporgere oltre il bordo
def load(p):
    c = Image.new('RGBA', (Z, Z), (0, 0, 0, 0)); c.paste(Image.open(p).convert('RGBA').resize((1024, 1024), Image.LANCZOS), (P, P))
    return np.asarray(c).astype(np.float32)

def hsv(a):
    r, g, b = a[..., 0] / 255, a[..., 1] / 255, a[..., 2] / 255
    mx = np.maximum(np.maximum(r, g), b); mn = np.minimum(np.minimum(r, g), b); d = mx - mn + 1e-6
    h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-6), 0)
    return h, s, mx

def keymask(a, lo, hi):
    h, s, val = hsv(a)
    return ((a[..., 3] > 128) & (s > .35) & (val > .25) & (h >= lo) & (h <= hi)).astype(np.float32)

def resize_mask(m, s):
    n = m.shape[0]; k = max(8, int(round(n * s)))
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((k, k), Image.BILINEAR)).astype(np.float32) / 255

def register(src, dst, N=256):
    """trova s,tx,ty (coordinate 1024) tali che dst(p) ~ src((p-t)/s): cioè src scalato di s e spostato di t combacia con dst"""
    f = Z / N
    S = resize_mask(src, N / Z); D = resize_mask(dst, N / Z)
    best = (-1, 1, 0, 0)
    P = 2 * N
    FD = np.fft.rfft2(np.pad(D, ((0, N), (0, N))))
    for s in np.arange(.86, 1.145, .01):
        Ss = resize_mask(S, s)
        k = Ss.shape[0]
        A = np.zeros((P, P), np.float32); A[:k, :k] = Ss
        c = np.fft.irfft2(FD * np.conj(np.fft.rfft2(A)), s=(P, P))
        i = np.unravel_index(np.argmax(c), c.shape)
        val = c[i] / (np.sqrt((Ss ** 2).sum() * (D ** 2).sum()) + 1e-6)
        if val > best[0]:
            ty, tx = i; ty = ty - P if ty > P / 2 else ty; tx = tx - P if tx > P / 2 else tx
            best = (val, s, tx * f, ty * f)
    return best

def warp(a, s, tx, ty):
    """immagine 1024 scalata di s e spostata di (tx,ty)"""
    im = Image.fromarray(a.astype(np.uint8), 'RGBA')
    k = int(round(Z * s)); im = im.resize((k, k), Image.LANCZOS)
    out = Image.new('RGBA', (Z, Z), (0, 0, 0, 0)); out.paste(im, (int(round(tx)), int(round(ty))))
    return np.asarray(out).astype(np.float32)

def dilate(m, r):
    out = m.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r:
                out = np.maximum(out, np.roll(np.roll(m, dy, 0), dx, 1))
    return out

def crop_info(path):
    """come tools/eroi_install.py: ritaglio sul contorno (margine 4) e altezza 560"""
    a = np.asarray(Image.open(path).convert('RGBA'))[..., 3]
    ys, xs = np.where(a > 16); H, W = a.shape
    x0, y0 = max(0, xs.min() - 4), max(0, ys.min() - 4); y1 = min(H, ys.max() + 5)
    return x0, y0, 560 / (y1 - y0), W

RASATI = []  # (il vecchio celta coi baffi; il nuovo nasce già rasato)  # come in eroi_testone.py
SOLO_F = os.environ.get('SOLO_BARBE') == '1'  # ricalcola solo barbe e baffi
out = json.load(open(f'{O}/elmi_piccoli.json')) if (SOLO_F or os.environ.get('SOLO_CORPO')) else {}; report = []  # con un solo corpo tiene gli altri
for body, dw in v['def'].items():
    pop = body.split('_')[0]
    if os.environ.get('SOLO_CORPO') and body != os.environ['SOLO_CORPO']: continue  # rifà un solo corpo (con SOLO_BARBE)
    base_p = f'{O}/{body}.png'
    if not os.path.exists(base_p): continue
    B = load(base_p); Bc = keymask(B, 160, 205)
    hair = keymask(B, 270, 345)
    ys, xs = np.where(hair > 0)
    if not len(ys): continue
    hx0, hx1, hy0, hy1 = xs.min(), xs.max(), ys.min(), ys.max(); hw = hx1 - hx0
    box = np.zeros((Z, Z), bool)
    box[0:int(hy1 + .12 * (hy1 - hy0)), max(0, int(hx0 - .35 * hw)):min(Z, int(hx1 + .35 * hw))] = True
    # varianti d'arma su cui andrà disegnato l'elmo (nomi dei file installati)
    targets = {dw: base_p}
    for r in v['reqs']:
        if r['body'] == body: targets[r['arma']] = f"{O}/v/{body}_{r['arma']}.png"
    for it in ogg['armi'][pop]:
        p = f'{O}/oggetti/{body}_{it[0]}.png'
        if os.path.exists(p): targets[it[0]] = p
    place = {}
    for wid, tp in targets.items():
        if not os.path.exists(tp): continue
        if wid == dw: s, tx, ty = 1, 0, 0; q = 1
        else:
            T = load(tp); q, s, tx, ty = register(Bc, keymask(T, 160, 205))
        x0, y0, k, W0 = crop_info(tp); f = W0 / 1024  # i webp vengono dall'originale alla sua risoluzione
        place[wid] = [s, tx, ty, x0 / f + P, y0 / f + P, k * f, round(float(q), 3)]
    layers = [(it[0], f'{O}/oggetti/{body}_{it[0]}.png') for it in ogg['elmi'][pop]] + [(m[1], f'{O}/barbe/{body}_{m[1]}.png') for m in barbe['meta'] if m[0] == body]
    if body in RASATI: layers = [l for l in layers if l[0] != 'f_no'] + [('f_baffi', None)]  # di base senza baffi: i baffi sono uno strato
    al = B[..., 3] > 40; fy = np.where(al.any(1))[0]; FH = fy.max() - fy.min()
    GR = body in ('celti_m', 'celti_f')  # disegnati già con la testa grande: il viso scende più in basso
    face = np.zeros((Z, Z), bool); face[hy0:int(hy0 + (.6 if GR else .45) * FH), max(0, int(hx0 - .1 * hw)):int(hx1 + .1 * hw)] = True
    box0 = box
    for lid, hp in layers:
        it = [lid]; isf = lid.startswith('f_')
        if SOLO_F and not isf: continue  # barba/baffi: stanno sul viso, anche lontano dai capelli
        if isf:  # barba e baffi: solo la parte bassa del viso (niente ciocche sparse di capelli)
            box = np.zeros((Z, Z), bool); box[int(hy0 + .2 * FH):int(hy0 + (.64 if GR else .52) * FH), max(0, int(hx0 - .1 * hw)):int(hx1 + .1 * hw)] = True
        else: box = box0
        if lid == 'f_baffi' and hp is None:  # i baffi del disegno originale diventano uno strato (il disegno base viene rasato)
            hb = hair > 0; con = hb & ~box
            for _ in range(600):
                g = (dilate(con.astype(np.float32), 1) > 0) & hb
                if (g == con).all(): break
                con = g
            mus0 = hb & box & ~con; mus = (1 - dilate(1 - mus0.astype(np.float32), 6)) > 0
            lab = np.zeros(mus.shape, np.int32); best = (0, 0); k = 0
            for (py, px) in zip(*np.where(mus)):
                if lab[py, px]: continue
                k += 1; st = [(py, px)]; lab[py, px] = k; n_ = 0
                while st:
                    cy_, cx_ = st.pop(); n_ += 1
                    for qy, qx in ((cy_ + 1, cx_), (cy_ - 1, cx_), (cy_, cx_ + 1), (cy_, cx_ - 1)):
                        if mus[qy, qx] and not lab[qy, qx]: lab[qy, qx] = k; st.append((qy, qx))
                if n_ > best[1]: best = (k, n_)
            if not best[0]: continue
            mus = (dilate((lab == best[0]).astype(np.float32), 8) > 0) & mus0
            dm = dilate(mus.astype(np.float32), 2); ys2, xs2 = np.where(dm > 0)
            lx0, lx1, ly0, ly1 = xs2.min(), xs2.max() + 1, ys2.min(), ys2.max() + 1
            lay = B.copy(); lay[..., 3] = lay[..., 3] * dm
            Image.fromarray(lay[ly0:ly1, lx0:lx1].astype(np.uint8), 'RGBA').save(f'assets/eroi/elmi/{body}_{lid}.webp', quality=88, method=4)
            mk = np.zeros((ly1 - ly0, lx1 - lx0, 4), np.uint8); mk[..., :3] = 255  # niente da cancellare sotto
            Image.fromarray(mk, 'RGBA').save(f'assets/eroi/elmi/{body}_{lid}_m.webp', lossless=True)
            out.setdefault(body, {})[lid] = {wid: [round((s2 * lx0 + tx2 - cx) * k_, 1), round((s2 * ly0 + ty2 - cy) * k_, 1), round(s2 * (lx1 - lx0) * k_, 1), round(s2 * (ly1 - ly0) * k_, 1)] for wid, (s2, tx2, ty2, cx, cy, k_, qq) in place.items()}
            out[body].pop('f_no', None); report.append((body, lid)); continue
        if not os.path.exists(hp): continue
        Hh = load(hp)
        q, s, tx, ty = register(keymask(Hh, 160, 205), Bc)  # porta il disegno con l'elmo sul corpo base
        Ha = warp(Hh, s, tx, ty)
        # differenza tollerante a piccoli spostamenti (il modello ridisegna l'arma qualche pixel più in là)
        dc = np.full((Z, Z), 1e9, np.float32); da = np.full((Z, Z), 1e9, np.float32)
        R = 1 if isf else 4  # le barbe hanno contorni sottili: niente tolleranza
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                Bs = np.roll(np.roll(B, dy, 0), dx, 1)
                dc = np.minimum(dc, np.abs(Ha[..., :3] - Bs[..., :3]).sum(-1) * np.maximum(Ha[..., 3], Bs[..., 3]) / 255)
                da = np.minimum(da, np.abs(Ha[..., 3] - Bs[..., 3]))
        diff = ((dc > 70) | (da > 100)) & box
        # solo ciò che è collegato alla testa, passando per zone "spesse" (così aste e lame sottili restano fuori)
        core = (1 - dilate(1 - diff.astype(np.float32), 4)) > 0
        seed = core & ((dilate(hair, 10) > 0) | (face if isf else False))
        for _ in range(400):
            g = (dilate(seed.astype(np.float32), 2) > 0) & core
            if (g == seed).all(): break
            seed = g
        draw = (dilate(seed.astype(np.float32), 6) > 0) & diff
        if not isf: draw &= ~((keymask(Ha, 270, 345) > 0) & ~(dilate(hair, 4) > 0))  # ciocche finite fuori dalla testa originale
        if not isf:
            # il viso intero viene dal disegno con l'elmo: prima restavano solo i pezzetti "diversi", e sul disegno di base
            # spuntavano ciocche sul viso, sopracciglia doppie e graffi. Pelle = colore del viso del disegno di base.
            hB, sB, vB = hsv(B); ref = face & (B[..., 3] > 200) & (hair == 0) & (sB > .15) & (sB < .7) & (vB > .35) & ((hB < 60) | (hB > 330))
            if ref.sum() > 500:
                pelle = np.median(B[ref][:, :3], 0)
                sk = face & (Ha[..., 3] > 128) & (keymask(Ha, 270, 345) == 0) & (np.abs(Ha[..., :3] - pelle).max(-1) < 55)
                fy0, fy1 = np.where(face.any(1))[0][[0, -1]]; fx0, fx1 = np.where(face.any(0))[0][[0, -1]]
                sub = sk[fy0:fy1 + 1, fx0:fx1 + 1]; lab = np.zeros(sub.shape, np.int32); sizes = [0]; hh_, ww_ = sub.shape
                def riempi(src, y, x, k):
                    st = [(y, x)]; lab[y, x] = k; n = 0
                    while st:
                        cy_, cx_ = st.pop(); n += 1
                        for qy, qx in ((cy_ + 1, cx_), (cy_ - 1, cx_), (cy_, cx_ + 1), (cy_, cx_ - 1)):
                            if 0 <= qy < hh_ and 0 <= qx < ww_ and src[qy, qx] and not lab[qy, qx]: lab[qy, qx] = k; st.append((qy, qx))
                    return n
                for (py, px) in zip(*np.where(sub)):
                    if not lab[py, px]: sizes.append(riempi(sub, py, px, len(sizes)))
                if max(sizes) > 2000:
                    F = np.isin(lab, [k for k, n in enumerate(sizes) if n > .15 * max(sizes)])
                    # un sopracciglio che tocca i capelli apriva il viso verso l'esterno e l'occhio restava fuori: prima si chiudono le fessure
                    Fd = dilate(F.astype(np.float32), 14); F = F | ((1 - dilate(1 - Fd, 14)) > 0)
                    # occhi, sopracciglia e bocca: i buchi chiusi dentro la pelle fanno parte del viso
                    lab[:] = 0; fuori = ~F; edge = np.zeros_like(F); edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
                    for (py, px) in zip(*np.where(fuori & edge)):
                        if not lab[py, px]: riempi(fuori, py, px, 1)
                    F = F | (fuori & (lab == 0))
                    Ff = np.zeros((Z, Z), bool); Ff[fy0:fy1 + 1, fx0:fx1 + 1] = F
                    draw = draw | (Ff & (Ha[..., 3] > 128))
        # capelli del corpo base spariti (dove ora c'è vuoto) o coperti dall'elmo
        near = dilate(hair, 8) > 0
        gone = near & box & (((B[..., 3] > 60) & (Ha[..., 3] < 90)) | ((hair > 0) & (keymask(Ha, 270, 345) == 0) & (dilate(draw.astype(np.float32), 6) > 0)))
        gr = 5 if isf else 2  # sul viso lo strato deborda un po': niente contorno dei vecchi baffi
        m = dilate((draw | gone).astype(np.float32), 2)
        dm = dilate(draw.astype(np.float32), gr)
        m = np.where(box, m, 0)
        ys2, xs2 = np.where(m > 0)
        if not len(ys2): continue
        lx0, lx1, ly0, ly1 = xs2.min(), xs2.max() + 1, ys2.min(), ys2.max() + 1
        lay = Ha.copy(); lay[..., 3] = lay[..., 3] * np.where(box, dm, 0)
        Image.fromarray(lay[ly0:ly1, lx0:lx1].astype(np.uint8), 'RGBA').save(f'assets/eroi/elmi/{body}_{it[0]}.webp', quality=88, method=4)
        mk = np.zeros((ly1 - ly0, lx1 - lx0, 4), np.uint8); mk[..., :3] = 255; mk[..., 3] = (m[ly0:ly1, lx0:lx1] * 255).astype(np.uint8)
        Image.fromarray(mk, 'RGBA').save(f'assets/eroi/elmi/{body}_{it[0]}_m.webp', lossless=True)
        boxes = {}
        for wid, (s2, tx2, ty2, cx, cy, k, qq) in place.items():
            boxes[wid] = [round((s2 * lx0 + tx2 - cx) * k, 1), round((s2 * ly0 + ty2 - cy) * k, 1), round(s2 * (lx1 - lx0) * k, 1), round(s2 * (ly1 - ly0) * k, 1)]
        out.setdefault(body, {})[it[0]] = boxes
        report.append((body, it[0], round(float(q), 3), {w: p[6] for w, p in place.items()}))
json.dump(out, open(f'{O}/elmi_piccoli.json', 'w'), separators=(',', ':'))
for r in report: print(r)
