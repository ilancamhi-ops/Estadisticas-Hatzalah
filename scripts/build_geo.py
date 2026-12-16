# Recorta y simplifica los límites comunales (caracena/chile-geojson, Región Metropolitana)
# para el mapa de cobertura. Lo Barnechea se recorta a su zona urbana.
import json, os, sys
from shapely.geometry import shape, mapping, box
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
# Uso: python3 build_geo.py rm.geojson   (escribe scripts/comunas_geo.json)
SRC=sys.argv[1]
KEEP=['Lo Barnechea','Las Condes','Vitacura','Providencia','Ñuñoa','La Reina','Peñalolén','Huechuraba','Recoleta','Santiago','Macul','Independencia','Conchalí','San Joaquín','Colina']
CLIP=box(-70.70,-33.52,-70.40,-33.30)
g=json.load(open(SRC))
feats=[]
for f in g['features']:
    n=f['properties']['Comuna']
    if n not in KEEP: continue
    geom=shape(f['geometry']).buffer(0).intersection(CLIP).simplify(0.0006,preserve_topology=True)
    if geom.is_empty: continue
    polys=[geom] if geom.geom_type=='Polygon' else [p for p in geom.geoms if p.geom_type=='Polygon']
    geom=unary_union([orient(p,sign=-1.0) for p in polys])
    if geom.geom_type=='Polygon': geom=orient(geom,sign=-1.0)
    else:
        from shapely.geometry import MultiPolygon
        geom=MultiPolygon([orient(p,sign=-1.0) for p in geom.geoms])
    def rnd(o):
        if isinstance(o,(list,tuple)): return [rnd(x) for x in o]
        return round(o,5)
    m=mapping(geom); m={'type':m['type'],'coordinates':rnd(m['coordinates'])}
    c=geom.representative_point()
    feats.append({'type':'Feature','properties':{'comuna':n,'lon':round(c.x,5),'lat':round(c.y,5)},'geometry':m})
code=open(__file__).read()
json.dump({'type':'FeatureCollection','features':feats,'meta':[{'label':'build_geo.py','value':code,'type':'code','lang':'python'},{'label':'Fuente','value':'github.com/caracena/chile-geojson (13.geojson, Región Metropolitana)'}]},open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'comunas_geo.json'),'w'),ensure_ascii=False)
print(len(feats))
