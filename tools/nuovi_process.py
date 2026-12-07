"""Scarica e normalizza ritratto, 5 pose e 2 fotogrammi di attesa dei 23 nuovi eroi
(originali in assets/originali_nuovi). Uso: python3 tools/nuovi_process.py <file_indirizzi> [id ...]
Il file degli indirizzi ha righe «<chiave> <ora>_<job>» separate da ';' o a capo:
la chiave è il nome dell'eroe (ritratto/guardia) oppure il numero 10*i+posa (i = posizione nell'elenco NAMES, da 1)."""
import os, sys, subprocess
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pose_process as pp, idle_process as ip
ROOT = pp.ROOT; O = os.path.join(ROOT, 'originali_nuovi'); SRC = os.path.join(ROOT, 'originali_pose_all')
os.makedirs(O, exist_ok=True); os.makedirs(SRC, exist_ok=True)
NAMES = ['ragnar', 'perseo', 'ulisse', 'ippolita', 'chirone', 'anansi', 'nahual', 'lamassu', 'maui', 'merlino', 'quetzal', 'fenrir',
         'teseo', 'edipo', 'vasilisa', 'bellerofonte', 'brunilde', 'sundiata', 'guanyu', 'tengu', 'enkidu', 'issunboshi', 'uccello']
PJ = {1: 'attack', 2: 'jump', 3: 'hurt', 4: 'cast', 5: 'idle2', 6: 'idle3'}
B = 'https://d8j0ntlcm91z4.cloudfront.net/user_3Fz5Jlhqeic2UyYsEKvMaeTB2YM/hf_20261207_'
ONLY = set(sys.argv[2:])
jobs = []
for item in open(sys.argv[1]).read().replace('\n', ';').split(';'):
    if not item.strip(): continue
    k, f = item.split()
    if k.isdigit():
        k = int(k); n = NAMES[k // 10 - 1]; p = PJ[k % 10]
    else:
        n, p = k, 'idle'
    if ONLY and n not in ONLY: continue
    jobs.append((os.path.join(O, f'{n}_{p}.png'), B + f + '.png'))
with ThreadPoolExecutor(12) as ex:
    list(ex.map(lambda j: subprocess.run(['curl', '-sS', '-f', '-o', j[0], j[1]], check=True), jobs))
print('scaricate', len(jobs))
for n in NAMES:
    if ONLY and n not in ONLY: continue
    need = [os.path.join(O, f'{n}_{p}.png') for p in pp.POSES + ['idle2', 'idle3']]
    if not all(os.path.exists(x) for x in need): print('manca qualcosa per', n); continue
    for p in pp.POSES + ['idle2', 'idle3']:
        subprocess.run(['cp', os.path.join(O, f'{n}_{p}.png'), os.path.join(SRC, f'{n}_{p}.png')])
    pp.process(n, [os.path.join(SRC, f'{n}_{p}.png') for p in pp.POSES], f=1.0)
    ip.process(n, [os.path.join(SRC, f'{n}_idle2.png'), os.path.join(SRC, f'{n}_idle3.png')])
    im = pp.load(os.path.join(O, f'{n}_idle.png')); k = 560 / im.height
    im.resize((round(im.width * k), 560), Image.LANCZOS).save(os.path.join(ROOT, 'warriors', f'{n}.webp'), quality=88)
    print('ok', n)
