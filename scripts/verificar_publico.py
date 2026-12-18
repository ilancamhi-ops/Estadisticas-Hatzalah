# Revisa data.js antes de publicar. Se detiene (código 1) si encuentra datos que no deben salir:
# campos de casos individuales, RUT, emails, teléfonos o datos por médico. Además informa los grupos chicos (n < 3).
# Uso: python3 verificar_publico.py ../data.js   (make_public.py lo corre solo al final)
import json, re, sys
txt = open(sys.argv[1] if len(sys.argv) > 1 else 'data.js', encoding='utf-8').read()
D = json.loads(txt[txt.index('=') + 1:].strip().rstrip(';'))
PROHIBIDOS = {'nombre', 'rut', 'direccion', 'dirección', 'lugar', 'motivo', 'id', 'llamado', 'fecha', 'paciente', 'paciente_rec',
              'telefono', 'teléfono', 'email', 'rows', 'casos', 'recurrentes', 'indic', 'historia', 'impresion', 'equipo', 'r1', 'medico', 'por_medico'}
PATRONES = {'RUT': r'\b\d{1,2}\.?\d{3}\.?\d{3}-[\dkK]\b', 'email': r'[\w.+-]+@[\w-]+\.[\w.]+', 'teléfono': r'\+?56\s?9\s?\d{4}\s?\d{4}'}
errores, chicos = [], {}
def recorrer(x, ruta):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in PROHIBIDOS and not ruta.startswith('comunas_geo'): errores.append(f'campo prohibido "{k}" en {ruta}')
            recorrer(v, f'{ruta}.{k}')
    elif isinstance(x, list):
        for i, v in enumerate(x): recorrer(v, f'{ruta}[{i}]')
    elif isinstance(x, str):
        for nombre, pat in PATRONES.items():
            if re.search(pat, x): errores.append(f'{nombre} en {ruta}: {x[:40]}')
for vista, v in D['views'].items():
    recorrer(v['calcs'], f'{vista}.calcs')
    m = v['mapa']
    n = sum(1 for f in m['hex'].values() for h in f if h['n'] < 3) + sum(1 for f in m['comunas'].values() for c in f.values() if c['n'] < 3)
    if n: chicos[vista] = n
    for f, cs in m.get('circ', {}).items():
        if any(c['n'] < 3 for c in cs): errores.append(f'círculo del mapa con menos de 3 rescates en {vista}.{f}')
recorrer({k: v for k, v in D.items() if k != 'views'}, 'raiz')
if chicos: print('Aviso: grupos del mapa con menos de 3 casos (se publican igual):', chicos)
if errores:
    print('ERROR: data.js tiene datos que no deben publicarse:\n  ' + '\n  '.join(errores[:30]))
    sys.exit(1)
print('Revisión de privacidad: ok')
