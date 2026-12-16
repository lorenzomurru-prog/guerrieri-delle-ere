"""Rende biondi capelli e barba di Thor (in origine rossi) cambiando solo il colore dei punti arancio-rossi molto saturi.
Uso: python3 tools/thor_biondo.py <entrata> <uscita> [qualità]   (png, webp o jpg; la trasparenza resta com'è)"""
import sys
import numpy as np
from PIL import Image

def biondo(im):
    rgba = im.convert('RGBA'); a = np.asarray(rgba).astype(np.float32) / 255
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = a[..., :3].max(-1); mn = a[..., :3].min(-1); d = mx - mn
    s = np.where(mx > 0, d / np.maximum(mx, 1e-6), 0); v = mx
    h = np.zeros_like(mx); m = d > 1e-6
    rm = m & (mx == r); gm = m & (mx == g) & ~rm; bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6; h[gm] = (b - r)[gm] / d[gm] + 2; h[bm] = (r - g)[bm] / d[bm] + 4
    h *= 60
    # quanto un punto è «capello rosso»: tinta arancio-rossa, colore pieno (la pelle è chiara e poco satura, la pelliccia è spenta)
    w = np.clip((h - 6) / 5, 0, 1) * np.clip((31 - h) / 5, 0, 1) * np.clip((s - .58) / .12, 0, 1) * np.clip((v - .3) / .12, 0, 1)
    h2 = h + w * (40 - h)                      # verso il giallo dorato
    s2 = s * (1 - .24 * w)                     # un po' meno carico
    v2 = np.clip(v * (1 + .22 * w) + .04 * w, 0, 1)   # più chiaro
    c = v2 * s2; hp = (h2 / 60) % 6; x = c * (1 - np.abs(hp % 2 - 1)); z = np.zeros_like(c); i = np.floor(hp).astype(int)
    R = np.choose(i, [c, x, z, z, x, c]); G = np.choose(i, [x, c, c, x, z, z]); B = np.choose(i, [z, z, x, c, c, x])
    mm = v2 - c
    out = np.dstack([R + mm, G + mm, B + mm, a[..., 3]])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA')

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; q = int(sys.argv[3]) if len(sys.argv) > 3 else 88
    im = biondo(Image.open(src))
    if dst.lower().endswith(('.jpg', '.jpeg')): im.convert('RGB').save(dst, quality=q)
    elif dst.lower().endswith('.webp'): im.save(dst, quality=q, method=6)
    else: im.save(dst)
