"""Prepara le animazioni dell'eroe del giocatore (assets/eroi/<popolo>_<m|f>_<arma>.webp).
Per ogni disegno crea:
 - assets/pose/eroe_<nome>_idle.webp : il disegno dentro la tela 760x640 delle pose (serve a tools/anim_build.py)
 - tools/anim_start/eroe_<nome>.jpg  : il fotogramma di partenza su verde per i video
 - tools/eroe_anim_box.json          : dove sta la tela rispetto al disegno (serve al gioco per mettere l'animazione sopra l'eroe)
Uso: python3 tools/eroe_anim_prep.py romani_m_gladio [altri ...]
Poi: video -> swift tools/frames.swift -> python3 tools/anim_build.py <cartella> eroe_<nome> ..."""
import sys, json, os
from PIL import Image
VW, VH, FIG_H, FIG_X, FIG_BOTTOM, MAXW = 1280, 720, 430, .30, 120, 520
bf = 'tools/eroe_anim_box.json'; box = json.load(open(bf)) if os.path.exists(bf) else {}
for n in sys.argv[1:]:
    d = Image.open(f'assets/eroi/{n}.webp').convert('RGBA'); w, h = d.size
    s = 560 / h; dw, dh = round(w * s), 560
    if dw > 720: s = 720 / w; dw, dh = 720, round(h * s)
    x0, y0 = (760 - dw) // 2, 620 - dh
    cv = Image.new('RGBA', (760, 640), (0, 0, 0, 0)); cv.alpha_composite(d.resize((dw, dh), Image.LANCZOS), (x0, y0))
    cv.save(f'assets/pose/eroe_{n}_idle.webp', quality=90, method=6)
    box[n] = [round(x0 / dw, 4), round(y0 / dh, 4), round(760 / dw, 4), round(640 / dh, 4)]   # sinistra, alto, larghezza, altezza della tela in unità del disegno
    bx0, by0, bx1, by1 = cv.getbbox(); bw, bh = bx1 - bx0, by1 - by0
    k = FIG_H / bh; fw, fh = max(1, int(bw * k)), FIG_H
    if fw > MAXW: k2 = MAXW / fw; fw = MAXW; fh = int(FIG_H * k2)
    X0 = int(VW * FIG_X) - fw // 2; Y0 = VH - fh - FIG_BOTTOM
    fig = cv.crop((bx0, by0, bx1, by1)).resize((fw, fh), Image.LANCZOS)
    bg = Image.new('RGBA', (VW, VH), (0, 255, 0, 255)); bg.alpha_composite(fig, (X0, Y0))
    bg.convert('RGB').save(f'tools/anim_start/eroe_{n}.jpg', quality=95)
    print(n, d.size, box[n])
json.dump(box, open(bf, 'w'), indent=0)
