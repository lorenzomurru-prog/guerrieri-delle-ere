"""Normalizza ritratto, 4 pose e 2 fotogrammi di attesa di eroi nuovi partendo da una cartella di originali.
Uso: python3 tools/nove_process.py <cartella_ritratti> <cartella_pose> id [id ...]
I ritratti si chiamano <id>.png, le pose <id>_{attack,jump,hurt,cast,idle2,idle3}.png."""
import os, sys, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pose_process as pp, idle_process as ip
ROOT = pp.ROOT; O = os.path.join(ROOT, 'originali_nuovi'); SRC = os.path.join(ROOT, 'originali_pose_all')
os.makedirs(O, exist_ok=True); os.makedirs(SRC, exist_ok=True)
R, P = sys.argv[1], sys.argv[2]
for n in sys.argv[3:]:
    shutil.copy(os.path.join(R, n + '.png'), os.path.join(O, n + '_idle.png'))
    for p in ['attack', 'jump', 'hurt', 'cast', 'idle2', 'idle3']: shutil.copy(os.path.join(P, f'{n}_{p}.png'), os.path.join(O, f'{n}_{p}.png'))
    for p in pp.POSES + ['idle2', 'idle3']: shutil.copy(os.path.join(O, f'{n}_{p}.png'), os.path.join(SRC, f'{n}_{p}.png'))
    pp.process(n, [os.path.join(SRC, f'{n}_{p}.png') for p in pp.POSES], f=1.0)
    ip.process(n, [os.path.join(SRC, f'{n}_idle2.png'), os.path.join(SRC, f'{n}_idle3.png')])
    im = pp.load(os.path.join(O, f'{n}_idle.png')); k = 560 / im.height
    im.resize((round(im.width * k), 560), Image.LANCZOS).save(os.path.join(ROOT, 'warriors', f'{n}.webp'), quality=88)
    print('ok', n)
