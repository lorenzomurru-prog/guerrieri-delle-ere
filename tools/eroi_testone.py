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

def bighead(a):
    cx, ny, H, hair = neck(a)
    # corpo più corto: tutto ciò che sta sotto il collo viene schiacciato in verticale
    im0 = Image.fromarray(a.astype(np.uint8), 'RGBA'); w, h = im0.size
    bot = im0.crop((0, ny, w, h)).resize((w, max(1, round((h - ny) * B))), Image.LANCZOS)
    n = Image.new('RGBA', (w, ny + bot.height)); n.paste(im0.crop((0, 0, w, ny)), (0, 0)); n.paste(bot, (0, ny))
    a = np.asarray(n).astype(np.float32); hair = hsvmask(a, 270, 345)
    h, w = a.shape[:2]; Y = np.arange(h)[:, None]
    reg = (a[..., 3] > 40) & (Y < ny + .03 * H)
    core = ero(reg, 5)  # aste e lame sottili restano fuori dalla testa
    seed = core & dil(hair & (Y < ny - .1 * H), 3)
    for _ in range(300):
        g = dil(seed, 2) & core
        if (g == seed).all(): break
        seed = g
    m = dil(seed, 6) & reg
    fade = np.clip((ny + .03 * H - Y) / (.07 * H), 0, 1)  # sfuma verso il collo
    head = a.copy(); head[..., 3] *= m * fade
    big = Image.fromarray(head.astype(np.uint8), 'RGBA').resize((round(w * S), round(h * S)), Image.LANCZOS)
    P = int(.4 * H)
    out = Image.new('RGBA', (w + 2 * P, h + P), (0, 0, 0, 0)); body = a.copy(); body[..., 3] *= 1 - m * fade  # via la testa piccola (e ciò che la tocca), così niente doppioni
    out.paste(Image.fromarray(body.astype(np.uint8), 'RGBA'), (P, P))
    out.alpha_composite(big, (round(P + cx - cx * S), round(P + ny - ny * S)))
    x0, y0, x1, y1 = out.getbbox()
    x0, y0 = max(0, x0 - 4), max(0, y0 - 4)
    out = out.crop((x0, y0, min(out.width, x1 + 4), min(out.height, y1 + 4)))
    # punto (x,y) della testa sul disegno piccolo -> sul disegno grande
    return out, (cx, ny, P - x0, P - y0)

E = json.load(open(f'{O}/elmi_piccoli.json')); T = {}
for f in sorted(glob.glob(f'{O}/piccoli/*.webp')):
    k = os.path.basename(f)[:-5]
    a = np.asarray(Image.open(f).convert('RGBA')).astype(np.float32)
    im, t = bighead(a); im.save(f'assets/eroi/{k}.webp', quality=88, method=4); T[k] = t
out = {}
for body, items in E.items():
    for lid, boxes in items.items():
        for w, (x, y, bw, bh) in boxes.items():
            if f'{body}_{w}' not in T: continue
            cx, ny, ox, oy = T[f'{body}_{w}']
            out.setdefault(body, {}).setdefault(lid, {})[w] = [round(cx + S * (x - cx) + ox, 1), round(ny + S * (y - ny) + oy, 1), round(bw * S, 1), round(bh * S, 1)]
json.dump(out, open('assets/eroi/elmi.json', 'w'), separators=(',', ':'))
print(len(T), 'disegni con la testa grande')
