# Genera data.js PÚBLICO: solo resultados agregados por vista (Todos, cada año, Solo APP), sin casos individuales.
# Entrada: casos_all.json (build_all.py) y pub/calcs.json (precompute.js). Salida: ../data.js
import json, math, os, subprocess, sys, statistics as st
here = os.path.dirname(os.path.abspath(__file__))
casos = json.load(open('casos_all.json'))['rows']
pre = json.load(open(os.path.join('pub', 'calcs.json')))
FILTROS = ['Todos', 'Rojo', 'Amarillo', 'Verde']
R = 0.6; LAT0, LON0 = -33.40, -70.55
kx, ky = 111.32 * math.cos(math.radians(LAT0)), 110.574
CLAT, CLON = 0.25 / ky, 0.25 / kx   # celda de ~250 m para los círculos
CIRC_MIN = 3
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
    if not rs: return {'n': 0, 'prom': None, 'med': None}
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
    # Círculos agrupados: celdas de ~250 m (nunca la dirección exacta), solo celdas con ≥ CIRC_MIN rescates.
    # Usa todos los casos incluidos con coordenadas (tengan o no tiempo de llegada). Posición = centro de la celda.
    ub = [r for r in sub_all if r['incluido'] and r['lat'] is not None and -33.48 <= r['lat'] <= -33.30 and -70.66 <= r['lon'] <= -70.42]
    circ = {}
    for f in FILTROS:
        cel = {}
        for r in ub:
            if f != 'Todos' and r['triage'] != f: continue
            k = (math.floor(r['lat'] / CLAT), math.floor(r['lon'] / CLON))
            c = cel.setdefault(k, {'Rojo': 0, 'Amarillo': 0, 'Verde': 0, 'Sin triage': 0})
            c[r['triage'] if r['triage'] in c else 'Sin triage'] += 1
        circ[f] = [{'lat': round((k[0] + 0.5) * CLAT, 5), 'lon': round((k[1] + 0.5) * CLON, 5), 'n': sum(c.values()),
                    'rojo': c['Rojo'], 'amarillo': c['Amarillo'], 'verde': c['Verde'], 'sin': c['Sin triage']}
                   for k, c in cel.items() if sum(c.values()) >= CIRC_MIN]
    return {'comunas': com, 'hex': hx, 'hex_km': R, 'circ': circ, 'circ_m': 250, 'circ_min': CIRC_MIN, 'n_ubicados': sum(1 for r in v if r['lat'] is not None), 'n_tiempo': len(v)}
VISTAS = {'todos': (lambda r: True, 'Todos los informes (formulario y app)'), 'app': (lambda r: r['fuente'] == 'app', 'Solo casos registrados con la app')}
for y in pre['anios']:
    VISTAS[f'todos-{y}'] = ((lambda y: lambda r: r['anio'] == y)(y), f'Informes del año {y}')
views = {}
for k, (f, titulo) in VISTAS.items():
    sub = [r for r in casos if f(r)]
    calcs = pre['views'][k]
    calcs.pop('recurrentes', None)   # datos por paciente: no se publican
    fechas = sorted(r['fecha'] for r in sub if r['fecha'])
    views[k] = {'calcs': calcs, 'mapa': mapa(sub), 'meta': {'titulo': titulo, 'desde': fechas[0], 'hasta': fechas[-1], 'informes': len(sub)}}
con_pos = [r for r in casos if r['incluido'] and r['lat'] is not None and -33.48 <= r['lat'] <= -33.30 and -70.66 <= r['lon'] <= -70.42]
m = 0.012
if not con_pos: print('Aviso: ningún caso con coordenadas (¿faltan los archivos geo*_por_fila.json?). El mapa queda vacío.')
bbox = None if not con_pos else [min(r['lon'] for r in con_pos) - m, min(r['lat'] for r in con_pos) - m, max(r['lon'] for r in con_pos) + m, max(r['lat'] for r in con_pos) + m]
geo = json.load(open(os.path.join(here, 'comunas_geo.json'))); geo.pop('meta', None)
pub = {'views': views, 'anios': pre['anios'], 'bbox': bbox, 'comunas_geo': geo}
open(os.path.join(here, '..', 'data.js'), 'w').write('// Datos agregados (sin casos individuales). Generado por scripts/make_public.py.\nwindow.HZ_DATA = ' + json.dumps(pub, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + ';\n')
print('ok', {k: (v['meta']['informes'], v['mapa']['n_ubicados']) for k, v in views.items()})
# Revisión de privacidad antes de publicar
sys.exit(subprocess.run([sys.executable, '-I', os.path.join(here, 'verificar_publico.py'), os.path.join(here, '..', 'data.js')]).returncode)
