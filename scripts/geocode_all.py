# Geocodifica direcciones de un Excel de informes (caché compartida geocache.json). Uso: geocode_all.py archivo.xlsx salida.json
import pandas as pd, json, time, os, re, sys, urllib.request, urllib.parse, socket
socket.setdefaulttimeout(20)
src, outp = sys.argv[1], sys.argv[2]
df = pd.read_excel(src, dtype=str)
cache = json.load(open('geocache.json')) if os.path.exists('geocache.json') else {}
# Nominatim (OpenStreetMap) pide que cada programa se identifique con un email de contacto; si no, puede bloquear las consultas.
# El email va en config_local.json (fuera del repo): {"contacto_email": "..."}
cfg = json.load(open('config_local.json')) if os.path.exists('config_local.json') else {}
UA = 'HatzalahChileDashboard/1.0' + (f" ({cfg['contacto_email']})" if cfg.get('contacto_email') else '')
def q(p):
    p = {**p, 'format': 'json', 'limit': 1, 'countrycodes': 'cl', 'viewbox': '-70.80,-33.25,-70.30,-33.60', 'bounded': 1}
    req = urllib.request.Request('https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(p), headers={'User-Agent': UA})
    time.sleep(1.05)
    try: return json.load(urllib.request.urlopen(req, timeout=20))
    except Exception: return []
out = json.load(open(outp)) if os.path.exists(outp) else {}
n = 0
for i, r in df.iterrows():
    key = f'{i}'
    if key in out: continue
    addr, com = r.iloc[15], r.iloc[16] if pd.notna(r.iloc[16]) and r.iloc[16] != 'Otra' else ''
    if pd.isna(addr): out[key] = None; continue
    main = re.split(r'\s+[—]\s+', str(addr))[0]
    main = re.sub(r'\b(depto|dpto|dto|depa|departamento|hab|habitación|casa|of|oficina|piso)\b\.?.*$', '', main, flags=re.I)
    main = re.sub(r',?\s*Santiago\b', '', main).strip(' ,.')
    cands = [{'q': f'{main}, {com}, Chile' if com and com.lower() not in main.lower() else f'{main}, Chile'}]
    parts = [p.strip() for p in main.split(',') if p.strip()]
    street = next((p for p in parts if re.search(r'\d', p)), None)
    if street:
        st = re.sub(r'^(Calle|Av\.?|Avenida|Pasaje|Psje\.?)\s+', '', street, flags=re.I)
        m = re.match(r'(.*?)\s+(\d+)', st)
        if m: cands.append({'street': f'{m.group(2)} {m.group(1)}', 'city': com or 'Santiago', 'country': 'Chile'})
    res = None
    for c in cands:
        k = json.dumps(c, ensure_ascii=False, sort_keys=True)
        if k not in cache:
            x = q(c); cache[k] = [float(x[0]['lat']), float(x[0]['lon']), x[0].get('addresstype')] if x else None
        if cache[k]: res = cache[k]; break
    out[key] = res; n += 1
    if n % 50 == 0:
        json.dump(cache, open('geocache.json', 'w'), ensure_ascii=False); json.dump(out, open(outp, 'w'))
        print(n, 'ok', sum(v is not None for v in out.values()), flush=True)
json.dump(cache, open('geocache.json', 'w'), ensure_ascii=False); json.dump(out, open(outp, 'w'))
print('fin', len(out), sum(v is not None for v in out.values()))
