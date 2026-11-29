"""Normalizza pose, fotogrammi di attesa e ritratti dei 22 eroi delle leggende (originali in assets/originali_eroi)."""
import os, sys, json, shutil
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import pose_process as pp, idle_process as ip
ROOT=pp.ROOT; O=os.path.join(ROOT,'originali_eroi'); SRC=os.path.join(ROOT,'originali_pose_all'); os.makedirs(SRC,exist_ok=True)
names=json.load(open(os.path.join(HERE,'eroi_jobs.json')))['names']
for n in names:
    for p in pp.POSES+['idle2','idle3']: shutil.copy(os.path.join(O,f'{n}_{p}.png'),os.path.join(SRC,f'{n}_{p}.png'))
    pp.process(n,[os.path.join(SRC,f'{n}_{p}.png') for p in pp.POSES])
    ip.process(n,[os.path.join(SRC,f'{n}_idle2.png'),os.path.join(SRC,f'{n}_idle3.png')])
    # ritratto per carte e schede: la guardia ritagliata, alta 560
    im=pp.load(os.path.join(O,f'{n}_idle.png')); k=560/im.height
    im.resize((round(im.width*k),560),Image.LANCZOS).save(os.path.join(ROOT,'warriors',f'{n}.webp'),quality=88)
    print('ok',n)
