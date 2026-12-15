"""Scarica e normalizza le 5 pose animate di un guerriero.
Uso: python3 tools/pose_process.py <id> <url_idle> <url_attack> <url_jump> <url_hurt> <url_cast>
Le pose vengono riscalate in base alla "massa" del personaggio e messe tutte su una tela 760x640
con i piedi sulla stessa linea, così non cambia dimensione passando da una posa all'altra.
"""
import os, sys, subprocess
from PIL import Image
ROOT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets')
POSES=['idle','attack','jump','hurt','cast']
W,H=760,640

def load(path):
    im=Image.open(path).convert('RGBA')
    a=im.getchannel('A').point(lambda v:0 if v<60 else v); im.putalpha(a)
    return im.crop(a.getbbox())

def squash(im,f,split=.55):
    """Accorcia busto e gambe (la parte sotto 'split' dell'altezza) di un fattore f, lasciando intatta la testa."""
    if f>=1: return im
    w,h=im.size; y=int(h*split)
    top=im.crop((0,0,w,y)); bot=im.crop((0,y,w,h)).resize((w,max(1,int((h-y)*f))),Image.LANCZOS)
    out=Image.new('RGBA',(w,y+bot.height),(0,0,0,0)); out.alpha_composite(bot,(0,y)); out.alpha_composite(top,(0,0))
    return out

# proporzioni: Alessandro e Cesare sono il riferimento (testa ~60%); gli altri vengono accorciati per avvicinarsi
SQUASH_FORTE={'spartaco','arminio','ramses','shaka','giovanna','riccardo','artemisia','freydis','takeko'}
# eroi delle leggende: generati già con la testa grande, non vanno accorciati
EROI={'legionario','oplita','vichingo','mongolo','zulu','samurai','cavaliere','aquila','shaolin','ussaro','artu','orlando','bradamante','robinhood','tell','sigfrido','beowulf','cuchulainn','ilya','achille','ercole','ettore',
      'sunwukong','mulan','momotaro','kintaro','gilgamesh','rostam','mwindo','sindbad','sandokan','corsaronero',
      'amina','alboino','khutulun','batrieu','benkei','viriato','elcid','zenobia','gajahmada','pachacutec','cuauhtemoc','geronimo','amanirenas','idia',
      'ragnar','perseo','ulisse','ippolita','chirone','anansi','nahual','lamassu','maui','merlino','quetzal','fenrir',
      'teseo','edipo','vasilisa','bellerofonte','brunilde','sundiata','guanyu','tengu','enkidu','issunboshi','uccello',
      'thor','loki','serse','carlomagno','bolivar','napoleone','vercingetorige','brianboru','shango',
      'babayaga','oni_rosso','oni_blu','oni_verde','kraken','medusa','idra','sfinge','minotauro','crono'}
def squash_factor(wid):
    if wid in ('alessandro','cesare') or wid in EROI: return 1.0
    return .72 if wid in SQUASH_FORTE else .85

def mass(im):
    return sum(1 for v in im.getchannel('A').get_flattened_data() if v>0)**.5

def process(wid,urls,f=None):
    f=squash_factor(wid) if f is None else f
    src=os.path.join(ROOT,'originali_pose_all'); os.makedirs(src,exist_ok=True)
    ims={}; fs=f
    for p,u in zip(POSES,urls):
        f=os.path.join(src,f'{wid}_{p}.png')
        if u.startswith('http'): subprocess.run(['curl','-sS','-o',f,u],check=True)
        im=squash(load(f),fs); ims[p]=(im,mass(im))
    idle,mi=ims['idle']; target=mi*(540/idle.height)
    for p in POSES:
        im,m=ims[p]; s=target/m
        im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
        if im.width>W-10 or im.height>H-10:
            k=min((W-10)/im.width,(H-10)/im.height); im=im.resize((round(im.width*k),round(im.height*k)),Image.LANCZOS)
        cv=Image.new('RGBA',(W,H),(0,0,0,0)); cv.alpha_composite(im,((W-im.width)//2,H-im.height-6))
        cv.save(os.path.join(ROOT,'pose',f'{wid}_{p}.webp'),quality=86)

if __name__=='__main__':
    process(sys.argv[1],sys.argv[2:7]); print('ok',sys.argv[1])
