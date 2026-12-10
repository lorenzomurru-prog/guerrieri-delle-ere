# prova: compone elmo + arma come fa il gioco -> scratchpad/elmi_prova.jpg   uso: python3 tools/eroi_elmi_prova.py <corpo...>
import json,sys
from PIL import Image, ImageChops
E=json.load(open('assets/eroi/elmi.json')); tiles=[]
for body in sys.argv[1:]:
    for el,boxes in E.get(body,{}).items():
        L=Image.open(f'assets/eroi/elmi/{body}_{el}.webp').convert('RGBA'); M=Image.open(f'assets/eroi/elmi/{body}_{el}_m.webp').convert('RGBA')
        for w,(x,y,bw,bh) in boxes.items():
            im=Image.open(f'assets/eroi/{body}_{w}.webp').convert('RGBA'); W,H=im.size
            c=Image.new('RGBA',(W+200,H+200),(0,0,0,0)); c.paste(im,(100,100))
            mm=M.resize((max(1,round(bw)),max(1,round(bh)))).split()[-1]; a=c.split()[-1]
            hole=Image.new('L',c.size,0); hole.paste(mm,(round(x)+100,round(y)+100))
            c.putalpha(ImageChops.subtract(a,hole))
            ll=L.resize((max(1,round(bw)),max(1,round(bh)))); c.alpha_composite(ll,(round(x)+100,round(y)+100))
            t=Image.new('RGBA',c.size,(70,70,95,255)); t.alpha_composite(c); t.thumbnail((220,260)); tiles.append(t)
cols=6; T=(220,260); rows=(len(tiles)+cols-1)//cols
s=Image.new('RGBA',(cols*T[0],rows*T[1]),(40,40,60,255))
for i,t in enumerate(tiles): s.paste(t,((i%cols)*T[0],(i//cols)*T[1]))
s.convert('RGB').save('/private/tmp/claude-501/s/571995040962/scratchpad/elmi_prova.jpg',quality=85)
print(len(tiles))
