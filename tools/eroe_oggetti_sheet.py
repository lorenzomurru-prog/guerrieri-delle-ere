# foglio di controllo: python3 tools/eroe_oggetti_sheet.py <indici...>
import json,sys
from PIL import Image
d=json.load(open('tools/eroe_oggetti_req.json')); idx=[int(x) for x in sys.argv[1:]]
n=len(idx); cols=6; rows=(n+cols-1)//cols; T=260
c=Image.new('RGBA',(cols*T,rows*T),(70,70,95,255))
for k,i in enumerate(idx):
    kind,body,iid=d['meta'][i]
    try: im=Image.open(f'assets/originali_protagonisti/oggetti/{body}_{iid}.png').convert('RGBA')
    except Exception: continue
    im.thumbnail((T,T)); c.paste(im,((k%cols)*T,(k//cols)*T),im)
c.convert('RGB').save('/private/tmp/claude-501/s/571995040962/scratchpad/sheet.jpg',quality=85)
