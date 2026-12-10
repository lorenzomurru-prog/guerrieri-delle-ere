# scarica i risultati: righe "indice url" da stdin -> assets/originali_protagonisti/oggetti/<body>_<id>.png
import json,sys,urllib.request,os
d=json.load(open('tools/eroe_oggetti_req.json'))
for line in sys.stdin:
    p=line.split()
    if len(p)<2: continue
    i=int(p[0]); kind,body,iid=d['meta'][i]
    out=f'assets/originali_protagonisti/oggetti/{body}_{iid}.png'
    os.system(f'curl -s -o "{out}" "{p[1]}"'); print('ok',out)
