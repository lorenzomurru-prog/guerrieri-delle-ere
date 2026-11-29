"""Scarica tutte le pose elencate in pose_urls.txt e le normalizza con pose_process.py."""
import os, sys, subprocess, shutil
from concurrent.futures import ThreadPoolExecutor
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import pose_process as pp
B='https://d8j0ntlcm91z4.cloudfront.net/user_3Fz5Jlhqeic2UyYsEKvMaeTB2YM/'
NAMES=['harald','riccardo','wallace','boudicca','takeko','hanzo','cavallopazzo','barbanera','tomoe','lakshmi','dartagnan','attila','annibale','saladino','bodhidharma','artemisia','freydis','kabel','giovanna','gengis','musashi','hatshepsut','spartaco','arminio','ramses','shaka']
PJ={1:'idle',2:'attack',3:'jump',4:'hurt',5:'cast'}
src=os.path.join(pp.ROOT,'originali_pose_all'); os.makedirs(src,exist_ok=True)
jobs=[]
for line in open(os.path.join(HERE,'pose_urls.txt')):
    k,f=line.split(); k=int(k); n=NAMES[k//10-1]; jobs.append((os.path.join(src,f'{n}_{PJ[k%10]}.png'),B+f+'.png'))
# le guardie dei primi 22 sono già state scaricate
for n in NAMES[:22]: shutil.copy(os.path.join(pp.ROOT,'proposte','guardie',n+'.png'),os.path.join(src,n+'_idle.png'))
with ThreadPoolExecutor(12) as ex: list(ex.map(lambda j:subprocess.run(['curl','-sS','-o',j[0],j[1]],check=True),jobs))
for n in NAMES:
    pp.process(n,[os.path.join(src,f'{n}_{p}.png') for p in pp.POSES]); print('ok',n)
