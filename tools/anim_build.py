# Animazioni vere dei guerrieri (attacco, attesa, mossa speciale, colpito) dai video su sfondo verde.
# 1) i video si generano partendo da tools/anim_start/<id>.jpg (la posa "idle" su verde, vedi sotto)
# 2) i fotogrammi si estraggono con: swift tools/frames.swift video.mp4 <cartella>/<id>_<tipo> 12
# 3) python3 tools/anim_build.py <cartella_fotogrammi> [id ...]
# Uscita: assets/anim/<id>_<tipo>.webp (griglia di fotogrammi) e assets/anim/anim.json con le misure.
# I fotogrammi sono ritagliati nello STESSO riquadro della posa assets/pose/<id>_idle.webp (760x640),
# allargato di un margine (MARG) per lasciare spazio ai movimenti: così nel gioco l'animazione combacia con la posa.
import sys, os, json, glob
import numpy as np
from PIL import Image

SRC = sys.argv[1]
ONLY = set(sys.argv[2:])
OUT = os.environ.get('ANIM_OUT', 'assets/anim')
MARG = {'l': .15, 'r': .45, 't': .22, 'b': .04}   # margini attorno al riquadro della posa (frazioni di 760x640)
SCALE = .34                                        # scala dei fotogrammi rispetto alla posa
# posizione della posa nel fotogramma di partenza (deve essere uguale a quella usata per tools/anim_start)
VW, VH, FIG_H, FIG_X, FIG_BOTTOM, MAXW = 1280, 720, 430, .30, 120, 520

def placement(wid):
    im = Image.open(f'assets/pose/{wid}_idle.webp').convert('RGBA')
    bx0, by0, bx1, by1 = im.getbbox()
    bw, bh = bx1 - bx0, by1 - by0
    s = FIG_H / bh; w = max(1, int(bw * s)); h = FIG_H
    if w > MAXW: s2 = MAXW / w; w = MAXW; h = int(FIG_H * s2); s = s * s2
    X0 = int(VW * FIG_X) - w // 2; Y0 = VH - h - FIG_BOTTOM
    return (bx0, by0, s, X0, Y0)

def region(wid):
    bx0, by0, s, X0, Y0 = placement(wid)
    # angolo (0,0) della tela 760x640 della posa, in coordinate del video
    ox, oy = X0 - bx0 * s, Y0 - by0 * s
    L = ox - MARG['l'] * 760 * s; T = oy - MARG['t'] * 640 * s
    R = ox + (1 + MARG['r']) * 760 * s; B = oy + (1 + MARG['b']) * 640 * s
    return (L, T, R, B)

def key(rgb):
    a = rgb.astype(np.float32); r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx = np.maximum(r, b); gs = g - mx
    k = np.clip((gs - 60) / 80, 0, 1) * np.clip((g - 120) / 80, 0, 1)   # 1 = sfondo verde puro
    alpha = 1 - k
    g2 = np.where(g > mx, g - (g - mx) * np.clip(k * 1.6, 0, .9), g)     # toglie l'alone verde dai bordi
    out = np.dstack([r, g2, b, alpha * 255])
    out[..., 3][out[..., 3] < 20] = 0
    return out.astype(np.uint8)

def fig_box(im):
    # riquadro del personaggio (tutto ciò che non è verde) in un fotogramma del video
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    m = (a[..., 1] - np.maximum(a[..., 0], a[..., 2])) < 60
    rows = np.where(m.sum(1) > 2)[0]; cols = np.where(m.sum(0) > 2)[0]
    if not len(rows): return None
    return cols.min(), rows.min(), cols.max(), rows.max()

def dezoom(files):
    # l'IA a volte fa uno zoom lento della "telecamera": primo e ultimo fotogramma hanno la stessa posa,
    # quindi dal loro confronto si ricava lo zoom e lo si annulla un po' alla volta su tutti i fotogrammi
    b0 = fig_box(Image.open(files[0])); b1 = fig_box(Image.open(files[-1]))
    if not b0 or not b1: return lambda im, i: im
    sc = (b1[3] - b1[1]) / max(1, b0[3] - b0[1])
    if abs(sc - 1) < .03: return lambda im, i: im
    p0 = ((b0[0] + b0[2]) / 2, b0[3]); p1 = ((b1[0] + b1[2]) / 2, b1[3])   # centro dei piedi
    n = max(1, len(files) - 1)
    def fix(im, i):
        t = i / n; si = 1 + (sc - 1) * t
        px, py = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
        return im.transform(im.size, Image.AFFINE, (si, 0, px - p0[0] * si, 0, si, py - p0[1] * si),
                            resample=Image.BICUBIC, fillcolor=(0, 255, 0))
    return fix

# l'eroe del giocatore può avere fotogrammi più grandi (più nitidi sui telefoni): HERO_SCALE=.51 python3 tools/anim_build.py ...
HERO_SCALE = float(os.environ.get('HERO_SCALE', SCALE))
LUNGE_MAX = 200   # di quanti punti del video può avanzare al massimo la testa dell'eroe (oltre uscirebbe dal riquadro)
def lunge_fix(files, unzoom):
    # l'eroe del giocatore si riconosce dai capelli magenta: se nello slancio la testa avanza più di LUNGE_MAX,
    # tutto il movimento in avanti viene accorciato in proporzione
    xs = []
    for i, f in enumerate(files):
        a = np.asarray(unzoom(Image.open(f).convert('RGB'), i)).astype(np.int16)
        m = (a[..., 0] > 150) & (a[..., 2] > 110) & (a[..., 1] < 90)
        c = np.nonzero(m)[1]; xs.append(float(c.mean()) if len(c) > 200 else None)
    x0 = next((x for x in xs if x is not None), None)
    if x0 is None: return None
    dx, last = [], 0
    for x in xs:
        if x is not None: last = x - x0
        dx.append(last)
    mx = max(dx)
    if mx <= LUNGE_MAX: return None
    k = 1 - LUNGE_MAX / mx
    return [int(round(max(0, d) * k)) for d in dx]

def frames_for(folder, wid):
    L, T, R, B = region(wid)
    sc = HERO_SCALE if wid.startswith('eroe_') else float(os.environ.get('BIG_SCALE', SCALE))
    fw, fh = round(760 * (1 + MARG['l'] + MARG['r']) * sc), round(640 * (1 + MARG['t'] + MARG['b']) * sc)
    res = []
    files = sorted(glob.glob(os.path.join(folder, 'f*.png')))
    unzoom = dezoom(files)
    back = lunge_fix(files, unzoom) if wid.startswith('eroe_') and folder.endswith('_attack') else None
    for i, f in enumerate(files):
        im = unzoom(Image.open(f).convert('RGB'), i)
        if back and back[i]:   # riporta indietro l'eroe che si è slanciato troppo avanti
            sh = Image.new('RGB', im.size, (0, 255, 0)); sh.paste(im, (-back[i], 0)); im = sh
        # ritaglio (anche fuori dal video: il fuori resta verde = trasparente)
        cr = Image.new('RGB', (int(R - L), int(B - T)), (0, 255, 0))
        cr.paste(im, (int(-L), int(-T)))
        cr = cr.resize((fw, fh), Image.LANCZOS)
        res.append(Image.fromarray(key(np.asarray(cr)), 'RGBA'))
    return res, fw, fh

def trim_attack(fr):
    # tiene solo la parte con il movimento (più un fotogramma prima e dopo)
    base = np.asarray(fr[0].getchannel('A')) > 128
    area = max(1, base.sum())
    act = [((np.asarray(f.getchannel('A')) > 128) ^ base).sum() / area > .06 for f in fr]
    idx = [i for i, v in enumerate(act) if v]
    if not idx: return fr
    a, b = max(0, idx[0] - 1), min(len(fr), idx[-1] + 2)
    return fr[a:b]

def sheet(fr, fw, fh, path):
    cols = min(8, len(fr)); rows = (len(fr) + cols - 1) // cols
    sh = Image.new('RGBA', (fw * cols, fh * rows), (0, 0, 0, 0))
    for i, f in enumerate(fr): sh.alpha_composite(f, ((i % cols) * fw, (i // cols) * fh))
    sh.save(path, quality=72, method=6)
    return cols

os.makedirs(OUT, exist_ok=True)
mf = os.path.join(OUT, 'anim.json')
meta = json.load(open(mf)) if os.path.exists(mf) else {}
for folder in sorted(glob.glob(os.path.join(SRC, '*_*'))):
    name = os.path.basename(folder); wid, kind = name.rsplit('_', 1)
    if ONLY and wid not in ONLY: continue
    if kind not in ('attack', 'idle', 'special', 'hurt', 'win') or not os.path.exists(f'assets/pose/{wid}_idle.webp'): continue
    fr, fw, fh = frames_for(folder, wid)
    fps = 12
    if kind in ('attack', 'special', 'hurt', 'win'):
        fr = trim_attack(fr)
        if len(fr) > 24: fr = fr[::2]   # nel gioco l'attacco dura ~0,6 s: metà fotogrammi bastano
    else: fr = fr[::2]; fps = 6          # l'attesa a 6 fotogrammi al secondo basta e pesa la metà
    cols = sheet(fr, fw, fh, f'{OUT}/{wid}_{kind}.webp')
    meta.setdefault(wid, {})[kind] = {'n': len(fr), 'c': cols, 'w': fw, 'h': fh, 'fps': fps}
    print(name, len(fr), 'fotogrammi', os.path.getsize(f'{OUT}/{wid}_{kind}.webp') // 1024, 'KB')
meta['_m'] = MARG
json.dump(meta, open(mf, 'w'), separators=(',', ':'))
