"""Fotogrammi di attesa (idle2, idle3): li normalizza esattamente come la posa di guardia,
così alternandoli il guerriero "respira" senza saltare.
Uso: python3 tools/idle_process.py <id> <url_idle2> <url_idle3>
"""
import os, sys, subprocess
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import pose_process as pp

def idle_original(wid):
    for d in ('originali_pose_all','originali_pose2'):
        f=os.path.join(pp.ROOT,d,f'{wid}_idle.png')
        if os.path.exists(f): return f
    raise FileNotFoundError(wid)

def place(im,s):
    im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
    if im.width>pp.W-10 or im.height>pp.H-10:
        k=min((pp.W-10)/im.width,(pp.H-10)/im.height); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS)
    cv=Image.new('RGBA',(pp.W,pp.H),(0,0,0,0)); cv.alpha_composite(im,((pp.W-im.width)//2,pp.H-im.height-6)); return cv

def process(wid,urls):
    f=pp.squash_factor(wid)
    idle=pp.squash(pp.load(idle_original(wid)),f); mi=pp.mass(idle); target=mi*(540/idle.height)
    src=os.path.join(pp.ROOT,'originali_pose_all'); os.makedirs(src,exist_ok=True)
    for k,u in zip(('idle2','idle3'),urls):
        p=os.path.join(src,f'{wid}_{k}.png')
        if u.startswith('http'): subprocess.run(['curl','-sS','-o',p,u],check=True)
        im=pp.squash(pp.load(p),f)
        # stessa scala della guardia: le varianti sono modifiche della stessa immagine
        place(im,target/mi).save(os.path.join(pp.ROOT,'pose',f'{wid}_{k}.webp'),quality=86)

if __name__=='__main__':
    process(sys.argv[1],sys.argv[2:4]); print('ok',sys.argv[1])
