"""Dopo tools/anim_build.py: aggiunge ad assets/anim/anim.json, per ogni eroe_<nome>, le misure che servono al gioco
per mettere elmo, barba e baffi sopra ogni fotogramma:
 - dm: [ox, oy, s]  un punto (u,v) del disegno assets/eroi/<nome>.webp sta nel fotogramma a (ox+u*s, oy+v*s)
 - dw: [larghezza, altezza] del disegno
 - hd: {attack:[dx0,dy0,dx1,dy1,...], idle:[...]}  spostamento della testa (centro dei capelli magenta) in ogni fotogramma
 - hc: [x, y] centro dei capelli nel disegno fermo, in punti del fotogramma: è il perno attorno a cui ruota la testa
 - hr: {attack:[gradi...], idle:[...]}  di quanto è inclinata la testa in ogni fotogramma (dal confronto tra centro dei capelli e centro del viso)
Uso: python3 tools/eroe_anim_meta.py"""
import json, numpy as np
from PIL import Image
MARG = {'l': .15, 'r': .45, 't': .22, 'b': .04}; SCALE = .34
mf = 'assets/anim/anim.json'; meta = json.load(open(mf))
def hair(a):
    a = a.astype(np.float32); r, g, b, al = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    mx = a[..., :3].max(-1); d = mx - a[..., :3].min(-1); dd = np.maximum(d, 1e-6)
    hu = np.where(mx == r, ((g - b) / dd) % 6, np.where(mx == g, (b - r) / dd + 2, (r - g) / dd + 4)) * 60
    hu = np.where(hu < 0, hu + 360, hu)
    return (al > 128) & (mx > 0) & (d / np.maximum(mx, 1) > .3) & (hu > 270) & (hu < 345)
def skin(a, ref):
    # pelle = colore vicino a quello del viso nel disegno fermo
    d = np.abs(a[..., :3].astype(np.float32) - ref).sum(-1)
    return (a[..., 3] > 128) & (d < 90)
def face_ang(a, hm, ref):
    # angolo del vettore capelli -> viso (solo la pelle vicina alla testa)
    ys, xs = np.nonzero(hm)
    if len(xs) < 30: return None
    hx, hy = xs.mean(), ys.mean(); R = (len(xs) ** .5) * .95
    sy, sx = np.nonzero(skin(a, ref))
    k = ((sx - hx) ** 2 + (sy - hy) ** 2) < R * R
    if k.sum() < 40: return None
    return float(np.degrees(np.arctan2(sy[k].mean() - hy, sx[k].mean() - hx)))
def cen(m):
    ys, xs = np.nonzero(m)
    return (float(xs.mean()), float(ys.mean()), len(xs)) if len(xs) > 30 else None
for wid, a in meta.items():
    if not wid.startswith('eroe_'): continue
    n = wid[5:]; d = Image.open(f'assets/eroi/{n}.webp').convert('RGBA'); w, h = d.size
    s = 560 / h; dw, dh = round(w * s), 560
    if dw > 720: s = 720 / w; dw, dh = 720, round(h * s)
    x0, y0 = (760 - dw) // 2, 620 - dh
    SCALE = a['idle']['w'] / (760 * (1 + MARG['l'] + MARG['r']))   # la scala si ricava dai fotogrammi: ogni eroe può averne una sua
    ox, oy, sc = (MARG['l'] * 760 + x0) * SCALE, (MARG['t'] * 640 + y0) * SCALE, dw / w * SCALE
    c0 = cen(hair(np.asarray(d))); rx, ry = ox + c0[0] * sc, oy + c0[1] * sc
    a['dm'] = [round(ox, 2), round(oy, 2), round(sc, 4)]; a['dw'] = [w, h]; a['hd'] = {}; a['hr'] = {}; a['hc'] = [round(rx, 1), round(ry, 1)]
    da = np.asarray(d); hm0 = hair(da); ys, xs = np.nonzero(hm0); R0 = (len(xs) ** .5) * .95
    reg = da[max(0, int(c0[1])):int(c0[1] + R0), max(0, int(c0[0] - R0 * .2)):int(c0[0] + R0)]   # zona del viso sotto i capelli
    ok = (reg[..., 3] > 200) & ~hair(reg) & (reg[..., 0] > reg[..., 2] + 25) & (reg[..., :3].max(-1) > 110)
    ref = np.median(reg[ok][:, :3], axis=0).astype(np.float32); a0 = face_ang(da, hm0, ref)
    for k in ('attack', 'idle', 'hurt', 'win'):
        if k not in a: continue
        m = a[k]; sh = np.asarray(Image.open(f'assets/anim/{wid}_{k}.webp').convert('RGBA')); out = []; last = (0, 0); rot = []; lr = 0
        for i in range(m['n']):
            cx, cy = (i % m['c']) * m['w'], (i // m['c']) * m['h']
            cell = sh[cy:cy + m['h'], cx:cx + m['w']]; hm = hair(cell); c = cen(hm)
            if c and c[2] > .45 * c0[2] * sc * sc:   # capelli coperti: tiene lo spostamento di prima
                last = (round(c[0] - rx), round(c[1] - ry)); an = face_ang(cell, hm, ref)
                if an is not None and a0 is not None: lr = max(-28, min(28, (an - a0 + 180) % 360 - 180))
            out += last; rot.append(lr)
        # toglie i salti di un solo fotogramma e ammorbidisce
        rot = [sorted(rot[max(0, i - 1):i + 2])[len(rot[max(0, i - 1):i + 2]) // 2] for i in range(len(rot))]
        rot = [(rot[max(0, i - 1)] + 2 * rot[i] + rot[min(len(rot) - 1, i + 1)]) / 4 for i in range(len(rot))]
        # conta solo quanto la testa si inclina rispetto all'inizio del movimento, e con prudenza (la stima è rumorosa,
        # soprattutto con l'arco davanti al viso); da fermo la testa non ruota
        rot = [0 if k == 'idle' else round(max(-14, min(14, (r - rot[0]) * .7))) for r in rot]
        a['hd'][k] = out; a['hr'][k] = rot
    print(wid, {k: (min(v), max(v)) for k, v in a['hr'].items()})
json.dump(meta, open(mf, 'w'), separators=(',', ':'))
