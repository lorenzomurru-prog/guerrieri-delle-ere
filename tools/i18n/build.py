"""Crea assets/lang/<lingua>.js dai file tools/i18n/<lingua>_*.json. Uso: python3 tools/i18n/build.py en es"""
import json,sys,os,glob
H=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(H,'..','..','assets','lang'); os.makedirs(OUT,exist_ok=True)
for L in sys.argv[1:]:
    heroes={}
    for f in sorted(glob.glob(os.path.join(H,f'{L}_heroes*.json'))):
        for k,v in json.load(open(f)).items():
            h={'name':v[0],'era':v[1],'p':[v[2],v[3]],'moves':v[4]}
            if len(v)>5 and v[5]: h['quote']=v[5]
            if len(v)>6 and v[6]: h['title']=v[6]
            heroes[k]=h
    bios={}
    for f in sorted(glob.glob(os.path.join(H,f'{L}_bios*.json'))): bios.update(json.load(open(f)))
    for k,b in bios.items():
        if k in heroes: heroes[k]['bio']=b
    uniq={}
    for f in sorted(glob.glob(os.path.join(H,f'{L}_uniq*.json'))): uniq.update(json.load(open(f)))
    data=json.load(open(os.path.join(H,f'{L}_misc.json'))); data['heroes']=heroes; data['uniq']=uniq; data['bios']=bool(bios)
    pf=os.path.join(H,f'{L}_popoli.json')
    if os.path.exists(pf): data['popoli']=json.load(open(pf))
    qf=os.path.join(H,f'{L}_quiz.json')  # quiz scritto a mano e indovinelli
    if os.path.exists(qf): data.update(json.load(open(qf)))
    ui=json.load(open(os.path.join(H,f'{L}_ui.json')))
    rules=json.load(open(os.path.join(H,f'{L}_rules.json')))
    js='window.LANG_PACK='+json.dumps({'ui':ui,'rules':rules,'data':data},ensure_ascii=False,separators=(',',':'))+';\n'
    open(os.path.join(OUT,f'{L}.js'),'w').write(js); print(L,'ok',len(js)//1024,'KB', len(heroes),'eroi', len(uniq),'uniche', len(ui),'frasi', len(bios),'storie')
