"""Dopo tools/anim_build.py: aggiunge ad assets/anim/anim.json, per ogni eroe_<nome>, le misure che servono al gioco
per mettere elmo, barba e baffi sopra ogni fotogramma:
 - dm: [ox, oy, s]  un punto (u,v) del disegno assets/eroi/<nome>.webp sta nel fotogramma a (ox+u*s, oy+v*s)
 - dw: [larghezza, altezza] del disegno
 - hd: {attack:[dx0,dy0,dx1,dy1,...], idle:[...]}  spostamento della testa (centro dei capelli magenta) in ogni fotogramma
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
def cen(m):
    ys, xs = np.nonzero(m)
    return (float(xs.mean()), float(ys.mean()), len(xs)) if len(xs) > 30 else None
for wid, a in meta.items():
    if not wid.startswith('eroe_'): continue
    n = wid[5:]; d = Image.open(f'assets/eroi/{n}.webp').convert('RGBA'); w, h = d.size
    s = 560 / h; dw, dh = round(w * s), 560
    if dw > 720: s = 720 / w; dw, dh = 720, round(h * s)
    x0, y0 = (760 - dw) // 2, 620 - dh
    ox, oy, sc = (MARG['l'] * 760 + x0) * SCALE, (MARG['t'] * 640 + y0) * SCALE, dw / w * SCALE
    c0 = cen(hair(np.asarray(d))); rx, ry = ox + c0[0] * sc, oy + c0[1] * sc
    a['dm'] = [round(ox, 2), round(oy, 2), round(sc, 4)]; a['dw'] = [w, h]; a['hd'] = {}
    for k in ('attack', 'idle'):
        if k not in a: continue
        m = a[k]; sh = np.asarray(Image.open(f'assets/anim/{wid}_{k}.webp').convert('RGBA')); out = []; last = (0, 0)
        for i in range(m['n']):
            cx, cy = (i % m['c']) * m['w'], (i // m['c']) * m['h']
            c = cen(hair(sh[cy:cy + m['h'], cx:cx + m['w']]))
            if c and c[2] > .45 * c0[2] * sc * sc: last = (round(c[0] - rx), round(c[1] - ry))   # capelli coperti: tiene lo spostamento di prima
            out += last
        a['hd'][k] = out
    print(wid, a['dm'], {k: (min(v[::2]), max(v[::2]), min(v[1::2]), max(v[1::2])) for k, v in a['hd'].items()})
json.dump(meta, open(mf, 'w'), separators=(',', ':'))
