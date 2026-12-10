# installa i disegni dell'eroe: ritaglia sul contorno, altezza 560, webp in assets/originali_protagonisti/piccoli/<popolo>_<m|f>_<arma>.webp
# (poi tools/eroi_elmi.py ritaglia elmi e barbe e tools/eroi_testone.py ingrandisce la testa e scrive in assets/eroi)
import json,os
os.makedirs('assets/originali_protagonisti/piccoli',exist_ok=True)
from PIL import Image
import numpy as np
v=json.load(open('tools/protagonisti_varianti.json')); n=0
src={}
for body,a in v['def'].items(): src[f'{body}_{a}']=f'assets/originali_protagonisti/{body}.png'
for r in v['reqs']: src[f"{r['body']}_{r['arma']}"]=f"assets/originali_protagonisti/v/{r['body']}_{r['arma']}.png"
o=json.load(open('tools/eroe_oggetti.json'))  # armi leggendarie
for body in v['def']:
    for it in o['armi'][body.split('_')[0]]: src[f'{body}_{it[0]}']=f'assets/originali_protagonisti/oggetti/{body}_{it[0]}.png'
for k,f in sorted(src.items()):
    if not os.path.exists(f): continue
    im=Image.open(f).convert('RGBA'); a=np.asarray(im)[...,3]; ys,xs=np.where(a>16)
    im=im.crop((max(0,xs.min()-4),max(0,ys.min()-4),min(im.width,xs.max()+5),min(im.height,ys.max()+5)))
    h=560; w=round(im.width*h/im.height); im=im.resize((w,h),Image.LANCZOS)
    im.save(f'assets/originali_protagonisti/piccoli/{k}.webp',quality=88,method=4); n+=1
print(n,'disegni installati')
