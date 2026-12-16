# Genera data.js PÚBLICO: solo resultados agregados por vista (Todos, cada año, Solo APP), sin casos individuales.
# Entrada: casos_all.json (build_all.py) y pub/calcs.json (precompute.js). Salida: ../data.js
import json, math, os, random, subprocess, sys, statistics as st
here = os.path.dirname(os.path.abspath(__file__))
casos = json.load(open('casos_all.json'))['rows']
pre = json.load(open(os.path.join('pub', 'calcs.json')))
# Médicos anónimos: cada médico recibe un número fijo ("Médico 3") guardado en medicos_numero.json (fuera del repo).
# Los médicos nuevos reciben los números siguientes en orden aleatorio, así el número no revela nombre, antigüedad ni volumen.
FNUM = 'medicos_numero.json'
NUM = json.load(open(FNUM)) if os.path.exists(FNUM) else {}
nuevos = sorted({r['medico'] for v in pre['views'].values() for r in v.get('por_medico', [])} - set(NUM))
random.shuffle(nuevos)
for m in nuevos: NUM[m] = len(NUM) + 1
json.dump(NUM, open(FNUM, 'w'), ensure_ascii=False, indent=0)
FILTROS = ['Todos', 'Rojo', 'Amarillo', 'Verde']
R = 0.6; LAT0, LON0 = -33.40, -70.55
kx, ky = 111.32 * math.cos(math.radians(LAT0)), 110.574
def hexkey(lat, lon):
    x, y = (lon - LON0) * kx, (lat - LAT0) * ky
    q = (math.sqrt(3) / 3 * x - y / 3) / R; rr = (2 / 3 * y) / R; s = -q - rr
    rq, rr2, rs = round(q), round(rr), round(s)
    dq, dr, ds = abs(rq - q), abs(rr2 - rr), abs(rs - s)
    if dq > dr and dq > ds: rq = -rr2 - rs
    elif dr > ds: rr2 = -rq - rs
    cx, cy = R * math.sqrt(3) * (rq + rr2 / 2), R * 1.5 * rr2
    return (rq, rr2), (round(LAT0 + cy / ky, 5), round(LON0 + cx / kx, 5))
def agg(rs):
    t = [r['t_llegada_r1'] for r in rs]
    return {'n': len(t), 'prom': round(st.mean(t), 1), 'med': round(st.median(t), 1)}
def mapa(sub_all):
    v = [r for r in sub_all if r['incluido'] and r['t_llegada_r1'] is not None]
    sub = lambda f: v if f == 'Todos' else [r for r in v if r['triage'] == f]
    com, hx = {}, {}
    for f in FILTROS:
        com[f] = {c: agg([r for r in sub(f) if r['comuna'] == c]) for c in sorted({r['comuna'] for r in sub(f)} - {'Sin dato', 'Otra'})}
        bins = {}
        for r in sub(f):
            if r['lat'] is None or not (-33.48 <= r['lat'] <= -33.30 and -70.66 <= r['lon'] <= -70.42): continue
            k, c = hexkey(r['lat'], r['lon'])
            bins.setdefault(k, {'c': c, 'rs': []})['rs'].append(r)
        hx[f] = [{'lat': b['c'][0], 'lon': b['c'][1], **agg(b['rs'])} for b in bins.values()]
    return {'comunas': com, 'hex': hx, 'hex_km': R, 'n_ubicados': sum(1 for r in v if r['lat'] is not None), 'n_tiempo': len(v)}
VISTAS = {'todos': (lambda r: True, 'Todos los informes (formulario y app)'), 'app': (lambda r: r['fuente'] == 'app', 'Solo casos registrados con la app')}
for y in pre['anios']:
    VISTAS[f'todos-{y}'] = ((lambda y: lambda r: r['anio'] == y)(y), f'Informes del año {y}')
views = {}
for k, (f, titulo) in VISTAS.items():
    sub = [r for r in casos if f(r)]
    calcs = pre['views'][k]
    calcs.pop('recurrentes', None)   # datos por paciente: no se publican
    for r in calcs.get('por_medico', []):
        r['medico'] = f"Médico {NUM[r['medico']]}"
    calcs.get('por_medico', []).sort(key=lambda r: int(r['medico'].split()[-1]))
    fechas = sorted(r['fecha'] for r in sub if r['fecha'])
    views[k] = {'calcs': calcs, 'mapa': mapa(sub), 'meta': {'titulo': titulo, 'desde': fechas[0], 'hasta': fechas[-1], 'informes': len(sub)}}
con_pos = [r for r in casos if r['incluido'] and r['lat'] is not None and -33.48 <= r['lat'] <= -33.30 and -70.66 <= r['lon'] <= -70.42]
m = 0.012
bbox = [min(r['lon'] for r in con_pos) - m, min(r['lat'] for r in con_pos) - m, max(r['lon'] for r in con_pos) + m, max(r['lat'] for r in con_pos) + m]
geo = json.load(open(os.path.join(here, 'comunas_geo.json'))); geo.pop('meta', None)
pub = {'views': views, 'anios': pre['anios'], 'bbox': bbox, 'comunas_geo': geo}
open(os.path.join(here, '..', 'data.js'), 'w').write('// Datos agregados (sin casos individuales). Generado por scripts/make_public.py.\nwindow.HZ_DATA = ' + json.dumps(pub, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n')
print('ok', {k: (v['meta']['informes'], v['mapa']['n_ubicados']) for k, v in views.items()})
# Revisión de privacidad antes de publicar
sys.exit(subprocess.run([sys.executable, '-I', os.path.join(here, 'verificar_publico.py'), os.path.join(here, '..', 'data.js')]).returncode)
