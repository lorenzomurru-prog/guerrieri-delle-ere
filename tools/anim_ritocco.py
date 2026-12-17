"""Ritocchi alle animazioni già costruite (assets/anim/*.webp), senza rifare i video:
1) sfuma il bordo destro dei fotogrammi dove l'arma esce dal riquadro (prima finiva con un taglio netto);
2) toglie l'alone verde rimasto dallo sfondo (solo verde acceso: i vestiti verde scuro non cambiano).
Uso: python3 tools/anim_ritocco.py [id ...]   (senza id: tutte quelle che hanno un taglio a destra)"""
import sys, json
import numpy as np
from PIL import Image
OUT = 'assets/anim'; FADE = 22
meta = json.load(open(f'{OUT}/anim.json')); only = set(sys.argv[1:])
for wid, v in meta.items():
    if wid == '_m' or (only and wid not in only): continue
    for k, m in v.items():
        if not isinstance(m, dict) or 'n' not in m: continue   # dm, dw, hd: misure dell'eroe, non animazioni
        p =f'{OUT}/{wid}_{k}.webp'; a = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32); ch = False
        r, g, b = a[..., 0], a[..., 1], a[..., 2]; mx = np.maximum(r, b)
        sp = (g - mx > 45) & (g > 150) & (a[..., 3] > 0)          # verde acceso = resto dello sfondo
        if only and sp.sum() > 20: a[..., 1] = np.where(sp, mx + (g - mx) * .15, g); a[..., 3] = np.where(sp & (g - mx > 110), a[..., 3] * .4, a[..., 3]); ch = True
        F = round(FADE * m['w'] / 413); ramp = np.linspace(1, 0, F) ** 1.5   # la sfumatura cresce con la misura dei fotogrammi
        for i in range(m['n']):
            x = (i % m['c']) * m['w']; y = (i // m['c']) * m['h']; f = a[y:y + m['h'], x:x + m['w']]
            if (f[:, -1, 3] > 100).sum() > 2: f[:, -F:, 3] *= ramp; ch = True
        if ch: Image.fromarray(a.clip(0, 255).astype(np.uint8), 'RGBA').save(p, quality=76, method=6); print('ritoccata', wid, k)
