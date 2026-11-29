"""Scarica e normalizza pose, fotogrammi di attesa e ritratti dei 14 guerrieri storici aggiunti dopo i leggendari
(originali in assets/originali_storici). Uso: python3 tools/storici_process.py [scarica]"""
import os, sys, json, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import pose_process as pp, idle_process as ip
ROOT=pp.ROOT; O=os.path.join(ROOT,'originali_storici'); SRC=os.path.join(ROOT,'originali_pose_all'); os.makedirs(SRC,exist_ok=True)
names=json.load(open(os.path.join(HERE,'storici_jobs.json')))['names']
PJ={1:'attack',2:'jump',3:'hurt',4:'cast',5:'idle2',6:'idle3'}
B='https://d8j0ntlcm91z4.cloudfront.net/user_3Fz5Jlhqeic2UyYsEKvMaeTB2YM/hf_20261129_'
if 'scarica' in sys.argv:
    jobs=[]
    for line in open(os.path.join(HERE,'storici_pose_urls.txt')):
        k,f=line.split(); k=int(k); n=names[k//10-1]; jobs.append((os.path.join(O,f'{n}_{PJ[k%10]}.png'),B+f+'.png'))
    with ThreadPoolExecutor(12) as ex: list(ex.map(lambda j:subprocess.run(['curl','-sS','-o',j[0],j[1]],check=True),jobs))
    print('scaricate',len(jobs))
for n in names:
    for p in pp.POSES+['idle2','idle3']: shutil.copy(os.path.join(O,f'{n}_{p}.png'),os.path.join(SRC,f'{n}_{p}.png'))
    pp.process(n,[os.path.join(SRC,f'{n}_{p}.png') for p in pp.POSES])
    ip.process(n,[os.path.join(SRC,f'{n}_idle2.png'),os.path.join(SRC,f'{n}_idle3.png')])
    im=pp.load(os.path.join(O,f'{n}_idle.png')); k=560/im.height
    im.resize((round(im.width*k),560),Image.LANCZOS).save(os.path.join(ROOT,'warriors',f'{n}.webp'),quality=88)
    print('ok',n)
