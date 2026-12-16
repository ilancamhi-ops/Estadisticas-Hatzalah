# Geocodifica las direcciones de los informes con Nominatim (1 consulta/s). Caché local; no se publica.
import pandas as pd, json, time, os, re, urllib.request, urllib.parse
df=pd.read_excel('data/rescates.xlsx',dtype=str)
cache=json.load(open('geocache.json')) if os.path.exists('geocache.json') else {}
def q(a):
    url='https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode({'q':a,'format':'json','limit':1,'countrycodes':'cl','viewbox':'-70.80,-33.25,-70.30,-33.60','bounded':1})
    req=urllib.request.Request(url,headers={'User-Agent':'HatzalahChileDashboard/1.0 (analisis interno)'})
    return json.load(urllib.request.urlopen(req,timeout=20))
out={}
for _,r in df.iterrows():
    rid=str(r.iloc[2]); addr=r.iloc[15]; com=r.iloc[16]
    if pd.isna(addr): continue
    a=re.split(r'\s+[—-]\s+',str(addr))[0].strip()
    if pd.notna(com) and com.lower() not in a.lower(): a=f'{a}, {com}'
    a=a+', Santiago, Chile'
    if a not in cache:
        try: res=q(a)
        except Exception as e: res=[]; print('err',rid,e)
        cache[a]=[float(res[0]['lat']),float(res[0]['lon']),res[0].get('addresstype')] if res else None
        time.sleep(1.1)
    out[rid]=cache[a]
json.dump(cache,open('geocache.json','w'),ensure_ascii=False)
json.dump(out,open('geo_por_caso.json','w'))
print(len(out), sum(v is not None for v in out.values()))
