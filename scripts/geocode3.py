import json,time,urllib.request,urllib.parse
def q(p):
    p={**p,'format':'json','limit':1,'countrycodes':'cl'}
    req=urllib.request.Request('https://nominatim.openstreetmap.org/search?'+urllib.parse.urlencode(p),headers={'User-Agent':'HatzalahChileDashboard/1.0 (analisis interno)'})
    time.sleep(1.1); return json.load(urllib.request.urlopen(req,timeout=20))
C={
'627':[{'q':'Club de Bridge Santiago, Vitacura'},{'street':'5428 Avenida Escrivá de Balaguer','city':'Vitacura'},{'q':'Escrivá de Balaguer 5428, Vitacura'}],
'647':[{'q':'Estadio Israelita Maccabi, Las Condes'},{'q':'Estadio Maccabi, Las Condes'},{'street':'8361 Avenida Las Condes','city':'Las Condes'}],
'689':[{'q':'Estadio Israelita Maccabi, Las Condes'},{'q':'Estadio Maccabi, Las Condes'},{'street':'8361 Avenida Las Condes','city':'Las Condes'}],
'656':[{'q':'Puente Nuevo, Las Condes'},{'q':'Puente Nuevo, Lo Barnechea'},{'q':'Kiosclub Las Condes'}],
'790':[{'street':'2955 Ramón Sotomayor Valdés','city':'Santiago'},{'q':'Ramón Sotomayor Valdés 2955'},{'q':'Sotomayor Valdés 2955, Las Condes'}],
'921':[{'q':'Mercaz Kehilati, Lo Barnechea'},{'street':'13495 Comandante Malbec','city':'Lo Barnechea'},{'q':'Comandante Malbec 13495, Lo Barnechea'},{'q':'Comandante Malbec, Lo Barnechea'}],
}
g=json.load(open('geo_por_caso.json'))
for rid,cs in C.items():
    for c in cs:
        try: r=q(c)
        except Exception as e: r=[]
        if r: print(rid,'OK',c,r[0]['display_name'][:110]); g[rid]=[float(r[0]['lat']),float(r[0]['lon']),r[0].get('addresstype')]; break
    else: print(rid,'FAIL')
json.dump(g,open('geo_por_caso.json','w'))
