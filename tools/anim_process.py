# Animazioni vere dei guerrieri: fotogrammi estratti da un video su sfondo verde -> fotogrammi scontornati per il gioco.
# Uso: python3 tools/anim_process.py <cartella_fotogrammi> <id_guerriero> <nome_animazione>
# I fotogrammi si estraggono dal video con: swift tools/frames.swift video.mp4 cartella 12
# Uscita: assets/anim/<id>_<nome>.webp (griglia di fotogrammi, 8 per riga) + assets/anim/<id>_<nome>.json
import sys, os, json, glob
import numpy as np
from PIL import Image

src, wid, name = sys.argv[1], sys.argv[2], sys.argv[3]
H = 300  # altezza di ogni fotogramma nel gioco
files = sorted(glob.glob(os.path.join(src, 'f*.png')))

def key(im):
    a = np.asarray(im.convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    # quanto il pixel è "verde schermo": il verde supera di molto rosso e blu
    gs = g - np.maximum(r, b)
    alpha = np.clip(1 - (gs - 40) / 70, 0, 1)
    # togli il riflesso verde dai bordi (despill)
    mx = np.maximum(r, b)
    g2 = np.where(g > mx, mx + (g - mx) * 0.15, g)
    out = np.dstack([r, g2, b, alpha * 255]).astype(np.uint8)
    o = Image.fromarray(out, 'RGBA')
    # pulisci i puntini isolati
    al = o.getchannel('A').point(lambda v: 0 if v < 24 else v)
    o.putalpha(al)
    return o

frames = [key(Image.open(f)) for f in files]
# riquadro comune a tutti i fotogrammi, così il personaggio non "salta"
box = None
for f in frames:
    bb = f.getbbox()
    if not bb: continue
    box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
pad = 6
box = (max(0, box[0] - pad), max(0, box[1] - pad), box[2] + pad, box[3] + pad)
frames = [f.crop(box) for f in frames]
w0, h0 = frames[0].size
s = H / h0
W = round(w0 * s)
frames = [f.resize((W, H), Image.LANCZOS) for f in frames]
COLS = 8
rows = (len(frames) + COLS - 1) // COLS
strip = Image.new('RGBA', (W * COLS, H * rows), (0, 0, 0, 0))
for i, f in enumerate(frames):
    strip.alpha_composite(f, ((i % COLS) * W, (i // COLS) * H))
os.makedirs('assets/anim', exist_ok=True)
strip.save(f'assets/anim/{wid}_{name}.webp', quality=82, method=6)
# dove sono i piedi nel primo fotogramma (per allineare l'animazione alla posa ferma)
a0 = np.asarray(frames[0].getchannel('A'))
cols = np.where(a0.max(axis=0) > 40)[0]
meta = {'n': len(frames), 'cols': COLS, 'w': W, 'h': H, 'fps': 12, 'cx': float((cols.min() + cols.max()) / 2 / W) if len(cols) else .5}
json.dump(meta, open(f'assets/anim/{wid}_{name}.json', 'w'))
print(wid, name, meta, os.path.getsize(f'assets/anim/{wid}_{name}.webp') // 1024, 'KB')
