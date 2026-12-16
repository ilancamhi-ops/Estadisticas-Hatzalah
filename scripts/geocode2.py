# Segundo intento para direcciones sin resultado: limpia depto/hab, prueba variantes.
import json, re, time, urllib.request, urllib.parse, pandas as pd
df=pd.read_excel('data/rescates.xlsx',dtype=str)
g=json.load(open('geo_por_caso.json')); cache=json.load(open('geocache.json'))
def q(a,struct=None):
    p={'format':'json','limit':1,'countrycodes':'cl','viewbox':'-70.80,-33.25,-70.30,-33.60','bounded':1}
    p.update(struct or {'q':a})
    req=urllib.request.Request('https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(p),headers={'User-Agent':'HatzalahChileDashboard/1.0 (analisis interno)'})
    time.sleep(1.1); return json.load(urllib.request.urlopen(req,timeout=20))
for _,r in df.iterrows():
    rid=str(r.iloc[2])
    if rid not in g or g[rid] is not None: continue
    raw=str(r.iloc[15]); com=r.iloc[16] if pd.notna(r.iloc[16]) else ''
    main=re.split(r'\s+[—]\s+',raw)[0]
    main=re.sub(r'\b(depto|dpto|hab|habitación)\b.*$','',main,flags=re.I)
    main=re.sub(r',?\s*Santiago\b','',main).strip(' ,.')
    parts=[p.strip() for p in main.split(',') if p.strip()]
    street=next((p for p in parts if re.search(r'\d',p)),None)
    cands=[]
    if street:
        st=re.sub(r'^(Calle|Av\.?|Avenida)\s+','',street,flags=re.I)
        m=re.match(r'(.*?)\s+(\d+)',st)
        if m: cands.append({'street':f'{m.group(2)} {m.group(1)}','city':com or 'Santiago','country':'Chile'})
        cands.append({'q':f'{st}, {com}, Chile'})
    cands.append({'q':f'{parts[0]}, {com}, Chile'})
    for c in cands:
        try: res=q(None,c)
        except Exception as e: res=[]
        if res: g[rid]=[float(res[0]['lat']),float(res[0]['lon']),res[0].get('addresstype')]; print(rid,'ok',c); break
    else: print(rid,'fail',main)
json.dump(g,open('geo_por_caso.json','w'))
