# Une los informes del formulario (dic 2023 - sep 2026) y de la app (desde sep 2026) en filas sin datos personales.
# Uso: python3 build_all.py   (lee data2/rescates2024.xlsx y data/rescates.xlsx; escribe casos_all.json)
import subprocess, sys, json, re, os
import datetime as _dt
import pandas as pd, numpy as np
from triage_motivo import ESPERADO, NOMBRE
from shabbat import es_shabbat, TZ

HERE = os.path.dirname(os.path.abspath(__file__))   # carpeta scripts/ del repo (los scripts se corren desde la carpeta de trabajo)
ACEPTAR = ['--aceptar-columnas'] if '--aceptar-columnas' in sys.argv else []
FUENTES = [('formulario', 'data2/rescates2024.xlsx', 'clean2024.pkl'), ('app', 'data/rescates.xlsx', 'clean_app.pkl')]
parts = []
for fuente, xlsx, pkl in FUENTES:
    p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'analyze.py'), xlsx, pkl] + ACEPTAR, capture_output=True, text=True)
    if p.returncode: sys.exit(p.stderr.strip())
    d = pd.read_pickle(pkl)
    d['fuente'] = fuente
    d['fila'] = range(len(d))
    parts.append(d)
d = pd.concat(parts, ignore_index=True)
low = lambda s: str(s).lower() if pd.notna(s) else ''

# IDs únicos
d['id'] = d['id'].astype(str)
dup = d.duplicated('id', keep=False)
d.loc[dup, 'id'] = d.loc[dup, 'id'] + '-' + d.loc[dup].groupby('id').cumcount().add(1).astype(str)

# Fecha con año imposible: se corrige con el año del número de rescate (AAAA-M-N)
for i in d.index[(d.fuente=='formulario') & (d.fecha.dt.year < 2023)]:
    y = str(d.at[i,'id'])[:4]
    if y.isdigit(): d.at[i,'fecha'] = d.at[i,'fecha'].replace(year=int(y))
# Fecha posterior al envío del informe (imposible): si la hora del llamado es anterior a la hora de envío, se usa el día del envío.
# Si no se puede deducir, queda como está y se avisa.
for i in d.index[(d.fuente=='formulario') & d.envio.notna() & d.fecha.notna() & (d.fecha > d.envio.dt.normalize())]:
    q = d.at[i,'qtr1m']; e = d.at[i,'envio']
    if pd.notna(q) and q <= e.hour*60 + e.minute: d.at[i,'fecha'] = e.normalize()
    else: print('Aviso: fecha posterior al envío, sin corregir:', d.at[i,'id'])
# Mes que no calza con el n.º de rescate (AAAA-M-N) y fecha >30 días antes del envío: se usa el mes del n.º de rescate
for i in d.index[(d.fuente=='formulario') & d.envio.notna() & d.fecha.notna()]:
    m = re.match(r'^(\d{4})-(\d{1,2})-', str(d.at[i,'id'])); f0 = d.at[i,'fecha']
    if not m or int(m.group(2)) == f0.month or (d.at[i,'envio'] - f0).days <= 30: continue
    try: nf = f0.replace(year=int(m.group(1)), month=int(m.group(2)))
    except ValueError: continue
    if nf <= d.at[i,'envio']: d.at[i,'fecha'] = nf

# Triage
d['triage'] = d['triage'].where(~d['triage'].astype(str).str.contains('No definido', na=False))

# Tiempos del formulario: llegada = llamado (0 min) y QTR4 00:00 se tratan como sin dato
f = d.fuente == 'formulario'
d.loc[f & (d.t_llegada.abs() < 0.5), 't_llegada'] = np.nan
d.loc[f & (d.qtr4m == 0), ['t_amb', 't_amb_vs_r1']] = np.nan
# Horas escritas a mano: errores AM/PM (+720 min) se corrigen; el resto de valores imposibles queda sin dato
def fix(x, tope=120):
    if pd.isna(x): return np.nan
    if 690 <= x <= 720 + tope: x -= 720
    return x if 0 <= x <= tope else np.nan
for c in ['t_llegada', 't_salida', 't_amb']:
    d.loc[f, c] = d.loc[f, c].map(fix)
d.loc[f & (d.t_amb_vs_r1.abs() > 180), 't_amb_vs_r1'] = np.nan

# Desenlace del formulario desde el campo Traslado
def traslado_form(t):
    t = low(t)
    if not t: return None
    if 'no requiere traslado' in t: return 'Observación / control ambulatorio'
    if 'decisión propia' in t or 'decision propia' in t: return 'Queda en domicilio (decisión propia)'
    if 'particular' in t: return 'Traslado propios medios'
    if 'hatzalah' in t: return 'Traslado móvil Hatzalah'
    if 'sapu' in t: return 'Derivado a SU (medio no registrado)'
    if any(k in t for k in ['rescate', 'samu', 'help', 'ambulancia', 'bomberos']): return 'Traslado ambulancia externa'
    return None
tf = d.loc[f, 'traslado'].map(traslado_form)
d.loc[f & tf.notna().reindex(d.index, fill_value=False), 'desenlace'] = tf.dropna()
# PCR del formulario
d.loc[f & d.pcr.notna(), 'desenlace'] = 'PCR'

# Avanzado = ambulancia + algún signo crítico
def critico(r):
    a = low(r.avdi); imp = low(r.impresion)
    return bool((r.pas < 90) or (r.sat < 90) or (r.fr > 30) or (r.fc > 130) or (r.fc < 40) or (r.gcs < 13)
                or any(k in a for k in ['dolor', 'incon', 'no respon']) or 'Positivo' in str(r.cinc)
                or any(k in imp for k in ['grave', 'inestable', 'crític', 'critic', 'pcr']))
d['critico'] = d.apply(critico, axis=1)
amb = d.desenlace.isin(['Traslado móvil Hatzalah', 'Traslado ambulancia externa', 'Traslado móvil avanzado'])
d.loc[amb & (d.critico | (d.desenlace == 'Traslado móvil avanzado')), 'desenlace'] = 'Traslado avanzado / crítico'

# Exclusión por poca información
clin = d[['pas', 'fc', 'sat']].notna().any(axis=1) | (d.avdi.notna() & ~d.avdi.astype(str).str.contains('No evaluado', na=False))
outc = d.indic.notna() | d.traslado.notna()
d.loc[(d.excl == '') & ~clin & ~outc, 'excl'] = 'poca información'

def cat(r):
    mo = low(r.motivo)
    if re.search(r'\bpcr\b|paro card|para cardiaco|paro resp|no respira', mo): return 'PCR'
    if low(r.tipo) == 'trauma' or re.search(r'ca[ií]d|trauma|golpe|corte|sangrado|sangrando|accidente|choque|colisi|atropell|volcam|tend[oó]n|apu[ñn]al|acuchill|\bmoto|luxac|esguin|fractur|herida|quemad|cortopun|electrocu|incendio', mo): return 'Trauma / caída'
    if re.search(r'acv|convuls|epilep|inconscien|semiconscien|compromiso de con|compromiso con|no respond|inconcien|visi[oó]n doble|desorient|habla|delir|somnol|adormec|lewis|aletarg|traposa|disartr|hemipar|p[eé]rdida de con|conocimiento|ecolalia|cincinn|par[aá]lisis|cefalea|jaqueca|dolor de cabeza|marcha|neurol|conciencia|debilidad (en )?(un |una |las |los )?(brazo|mano|pierna)', mo): return 'Neurológico / conciencia'
    if re.search(r'disnea|disena|respir|respit|satur|\bsat\b|desatur|asma|epoc|\btos\b|atorad|atragant|ovace|o2|ox[ií]geno|ahogo|asfixia|apnea|neumon', mo): return 'Respiratorio'
    if re.search(r'precord|pecho|tor[aá]cic|iam|palpit|taquic|bradic|arr[ií]tm|extras[ií]st|marcapas|frecuencia card|dolor (en )?(el )?brazo|transpiraci[oó]n (helada|fr[ií]a)|sudoraci[oó]n fr[ií]a', mo): return 'Cardiovascular'
    if re.search(r's[ií]ncope|sincope|precin|presinc|desmay|desvan|devanec|lipotim|mareo|mareada|v[eé]rtigo|presi[oó]n|hipotens|hipertens|\bhta\b|\bpa\b|equilibrio', mo): return 'Síncope / mareo / PA'
    if re.search(r'v[oó]mit|abdom|est[oó]mago|estomacal|diarrea|epig|colonos|n[aá]use|gastrit|c[oó]lico|estre[ñn]|estitic|intestin|hematemes|deshidrat|rectorrag', mo): return 'Digestivo'
    if re.search(r'alerg|anafil|ahock|schock|ronchas|rush|intoxic|sobredosis|\bod\b|\boh\b|picad|mordedura|cloro', mo): return 'Alergia / intoxicación'
    if re.search(r'p[aá]nico|angustia|ansiedad|autol[ií]sis|suicid|psic[oó]t|agitaci', mo): return 'Salud mental'
    if re.search(r'hipoglic|hiperglic|\bgluc|diabet', mo): return 'Glicemia / diabetes'
    if re.search(r'fiebre|febril|tercian|tersian|tirit|escalofr|resfr|gripe|influenza|infecci|\bitu\b|covid|viral|congesti', mo): return 'Fiebre / infección'
    if re.search(r'decai|debil|fuerza|cansancio|fatiga|agotam|malestar|postrad|levantar|descompens|inespec', mo): return 'Decaimiento / debilidad'
    return 'Otro'
d['categoria'] = d.apply(cat, axis=1)
grp = {'Traslado avanzado / crítico': 'Traslado / derivación a SU', 'Traslado móvil Hatzalah': 'Traslado / derivación a SU',
       'Traslado ambulancia externa': 'Traslado / derivación a SU', 'Traslado propios medios': 'Traslado / derivación a SU',
       'Derivado a SU (medio no registrado)': 'Traslado / derivación a SU', 'Observación / control ambulatorio': 'Queda en domicilio',
       'Queda en domicilio (decisión propia)': 'Queda en domicilio', 'Sin registro': 'Sin registro', 'PCR': 'PCR'}
d['desenlace_grupo'] = d.desenlace.map(grp).fillna('Sin registro')

def nivel(r):
    imp = low(r.impresion)
    if r.desenlace in ('Traslado avanzado / crítico', 'PCR') or 'grave' in imp or 'inestable' in imp or r.nflags >= 2: return 'Alto'
    if r.desenlace_grupo == 'Traslado / derivación a SU' or r.nflags == 1: return 'Medio'
    if r.desenlace_grupo == 'Queda en domicilio': return 'Bajo'
    return 'Sin datos'
d['nivel_real'] = d.apply(nivel, axis=1)
rk = {'Rojo': 3, 'Amarillo': 2, 'Verde': 1, 'Alto': 3, 'Medio': 2, 'Bajo': 1}
def conc(t, e):
    a = rk.get(t); b = rk.get(e)
    if a is None or b is None: return 'Sin datos'
    if a == b: return 'Concordante'
    if a > b: return 'Sobre-triage'
    return 'Sub-triage leve' if b - a == 1 else 'Sub-triage grave'
d['concordancia'] = [conc(t, e) for t, e in zip(d.triage, d.nivel_real)]

# Triage sugerido (asignado caso a caso leyendo el motivo). Clave: n.º de rescate.
# Formulario: scripts/triage2024.json {n.º de rescate: letra}. Si no existe, se crea una vez desde triage2024.txt
# (una letra por fila, en el orden del Excel), solo si el n.º de letras coincide con el n.º de filas.
F24 = os.path.join(HERE, 'triage2024.json')
if os.path.exists(F24):
    T24 = json.load(open(F24))
else:
    letras = ''.join(l.split(':')[1].strip() for l in open(os.path.join(HERE, 'triage2024.txt')) if l.strip())
    ids24 = d.loc[d.fuente == 'formulario', 'id'].tolist()
    if len(letras) != len(ids24):
        sys.exit(f'ERROR: triage2024.txt tiene {len(letras)} letras y el formulario {len(ids24)} filas. No se puede alinear.')
    T24 = dict(zip(ids24, letras))
    json.dump(T24, open(F24, 'w'), ensure_ascii=False, indent=0)
    print('Se creó scripts/triage2024.json (subirlo al repo; triage2024.txt ya no se usa).')
def sug(r):
    return NOMBRE.get((ESPERADO if r.fuente == 'app' else T24).get(r.id))
d['triage_motivo'] = d.apply(sug, axis=1)
d['conc_motivo'] = [conc(t, e) for t, e in zip(d.triage, d.triage_motivo)]

def ag(e):
    if pd.isna(e): return 'Sin dato'
    return '<18' if e < 18 else '18–64' if e < 65 else '65–79' if e < 80 else '80+'

# Pacientes recurrentes y nuevos llamados: por RUT (si es válido) o, si no hay RUT, por nombre (sin "NN").
# El RUT y el nombre se usan solo aquí, en la carpeta de trabajo; no pasan a casos_all.json ni a la página.
def rut_ok(x):
    s = re.sub(r'[^0-9kK]', '', str(x) if pd.notna(x) else '').upper()
    if len(s) < 8 or not s[:-1].isdigit(): return ''
    cuerpo, dv = s[:-1].lstrip('0'), s[-1]
    t, m = 0, 2
    for c in reversed(cuerpo): t += int(c) * m; m = 2 if m == 7 else m + 1
    esp = {10: 'K', 11: '0'}.get(11 - t % 11, str(11 - t % 11))
    return 'rut:' + cuerpo if dv == esp and len(cuerpo) >= 7 else ''
import unicodedata
def _norm(x):
    t = unicodedata.normalize('NFKD', str(x) if pd.notna(x) else '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'\s+', ' ', re.sub(r'[^a-z ]', ' ', t)).strip()
nom = d.nombre.map(_norm)
nom = nom.where(~nom.isin(['nn', 'n n', 'ne', 'nd', 'sin nombre', 'desconocido', 'no', 'paciente', 'nn nn']) & (nom.str.len() >= 5) & (nom.str.count(' ') >= 1), '')
# Mismo paciente escrito distinto ("nombre apellido" / "nombre apellido apellido2"): si todas las palabras del nombre
# corto están en un único nombre más largo, con el mismo primer nombre, sexo igual y edad compatible, se unen.
_info = d.assign(_n=nom)[nom != ''].groupby('_n').agg(edad=('edad', 'median'), sexo=('sexo', 'first'))
_canon = {}
for n in sorted(_info.index, key=len):
    a = n.split(); cands = []
    for m in _info.index:
        b = m.split()
        if m == n or len(b) <= len(a) or a[0] != b[0] or not set(a) <= set(b): continue
        if _info.at[n, 'sexo'] != _info.at[m, 'sexo'] and pd.notna(_info.at[n, 'sexo']) and pd.notna(_info.at[m, 'sexo']): continue
        e1, e2 = _info.at[n, 'edad'], _info.at[m, 'edad']
        if pd.notna(e1) and pd.notna(e2) and abs(e1 - e2) > 3: continue
        cands.append(m)
    if len(cands) == 1: _canon[n] = cands[0]
def _raiz(n):
    while n in _canon: n = _canon[n]
    return n
nom = nom.map(_raiz)
ruts = d.rut.map(rut_ok)
# Si un nombre aparece alguna vez con RUT válido, sus informes sin RUT se unen a ese RUT
nom_a_rut = {n: r for n, r in zip(nom, ruts) if n and r}
key = pd.Series([r or nom_a_rut.get(n) or ('nom:' + n if n else '') for r, n in zip(ruts, nom)], index=d.index)
d['_key'] = key
# Informes duplicados (el mismo rescate informado dos veces): mismo paciente, mismo día y llamado con ≤30 min de diferencia.
# Se conserva el informe más completo; el otro se excluye de todos los cálculos.
_llen = d.notna().sum(axis=1)
for k, g in d[(d._key != '') & (d.excl == '')].groupby('_key'):
    g = g.sort_values(['fecha', 'qtr1m'])
    idx = list(g.index)
    for a, b in zip(idx, idx[1:]):
        if d.at[a, 'excl'] or d.at[b, 'excl']: continue
        if d.at[a, 'fecha'] != d.at[b, 'fecha'] or pd.isna(d.at[a, 'qtr1m']) or pd.isna(d.at[b, 'qtr1m']): continue
        if abs(d.at[a, 'qtr1m'] - d.at[b, 'qtr1m']) <= 30:
            d.at[a if _llen[a] < _llen[b] else b, 'excl'] = 'duplicado'
cnt = key[(key != '') & (d.excl != 'duplicado')].value_counts()
d['recurrente'] = key.map(lambda k: bool(k) and cnt.get(k, 0) > 1) & (d.excl != 'duplicado')
# Id anónimo de paciente (solo en casos_all.json, nunca en la página): para contar pacientes únicos en la demografía
_pk = {k: f'K{i}' for i, k in enumerate(sorted(set(key) - {''}))}
d['_pac'] = [_pk[k] if k else f'U{i}' for i, k in zip(d.index, key)]
recs = [k for k in cnt.index if cnt[k] > 1]
pid = {k: f'P{i+1:03d}' for i, k in enumerate(sorted(recs, key=lambda k: -cnt[k]))}
d['t_escena_ok'] = d.t_escena.where(d.t_escena <= 240)
def _llam(r):
    if pd.isna(r.fecha) or pd.isna(r.qtr1m): return None
    return _dt.datetime.combine(r.fecha.date(), _dt.time(int(r.qtr1m // 60), int(r.qtr1m % 60))).replace(tzinfo=TZ)
d['_t'] = [_llam(r) for _, r in d.iterrows()]
gap = {}
for k, g in d[(d._key != '') & (d.excl != 'duplicado')].groupby('_key'):
    ts = sorted([(t, i) for i, t in zip(g.index, g._t) if t is not None])
    for (t0, i0), (t1, _) in zip(ts, ts[1:]):
        gap[i0] = (t1 - t0).total_seconds() / 3600
d['_gap'] = pd.Series(gap)

# Médico de turno (nombre normalizado; la página pública no muestra médicos por separado)
# medicos_alias.json (fuera del repo): [["texto a buscar", "Dr. Apellido"], ...]
MED = json.load(open('medicos_alias.json')) if os.path.exists('medicos_alias.json') else []
def medico(x):
    t = low(x)
    if not t: return 'Sin dato'
    for k, v in MED:
        if k in t: return v
    if 'no se hizo' in t: return 'Sin llamada al médico'
    if 'no había' in t or 'no habia' in t: return 'Sin médico disponible'
    return 'Otro'

# Coordenadas (geocode_all.py: una entrada por fila del Excel). geo_por_caso.json (por n.º de rescate) es el formato antiguo de la app.
cargar = lambda f: json.load(open(f)) if os.path.exists(f) else None
G_APP_FILA, G_APP_ID = cargar('geo_app_por_fila.json'), cargar('geo_por_caso.json') or {}
G_FORM = cargar('geo2024_por_fila.json') or {}
def geo(r):
    if r.fuente == 'app': g = G_APP_FILA.get(str(r.fila)) if G_APP_FILA is not None else G_APP_ID.get(r.id)
    else: g = G_FORM.get(str(r.fila))
    return (round(g[0], 3), round(g[1], 3)) if g else (None, None)

r2 = lambda x: None if pd.isna(x) else round(float(x), 1)
rows = []
for i, r in d.iterrows():
    t = r._t
    lat, lon = geo(r)
    rows.append({
        'id': r.id, 'fuente': r.fuente, 'incluido': r.excl == '', 'exclusion': r.excl or None,
        'fecha': r.fecha.strftime('%Y-%m-%d') if pd.notna(r.fecha) else None,
        'anio': int(r.fecha.year) if pd.notna(r.fecha) else None,
        'hora': None if pd.isna(r.qtr1m) else int(r.qtr1m // 60),
        'edad': None if pd.isna(r.edad) else int(r.edad), 'grupo_edad': ag(r.edad),
        'sexo': r.sexo if pd.notna(r.sexo) else 'Sin dato',
        'comuna': r.comuna if pd.notna(r.comuna) and r.comuna != 'Otra' else ('Otra' if r.comuna == 'Otra' else 'Sin dato'),
        'triage': r.triage if pd.notna(r.triage) else 'Sin triage', 'tipo': r.tipo if pd.notna(r.tipo) else 'Sin dato',
        'motivo': r.motivo if pd.notna(r.motivo) else None, 'categoria': r.categoria,
        'desenlace': r.desenlace, 'desenlace_grupo': r.desenlace_grupo,
        'alertas': ', '.join(r.alertas) or None, 'n_alertas': int(r.nflags),
        'nivel_real': r.nivel_real, 'concordancia': r.concordancia,
        't_salida': r2(r.t_salida), 't_llegada_r1': r2(r.t_llegada), 't_llegada_amb': r2(r.t_amb),
        't_escena': r2(r.t_escena_ok), 'escena_cierre_tardio': bool(r.t_escena > 240) if pd.notna(r.t_escena) else False,
        'amb_antes_r1': None if pd.isna(r.t_amb_vs_r1) else bool(r.t_amb_vs_r1 < 0),
        'recurrente': bool(r.recurrente), 'paciente_rec': pid.get(r._key) if r.recurrente else None, 'pac': r._pac,
        'llamado': t.strftime('%Y-%m-%d %H:%M') if t else None, 'shabbat': es_shabbat(t),
        'dia': ['Lun', 'Mar', 'Mié', 'Jue', 'Vie', 'Sáb', 'Dom'][t.weekday()] if t else None,
        'franja': None if pd.isna(r.qtr1m) else ('Madrugada 00–07' if r.qtr1m < 480 else 'Día 08–19' if r.qtr1m < 1200 else 'Noche 20–23'),
        't_espera_amb': r2(r.t_amb_vs_r1), 'horas_a_rellamada': r2(r._gap),
        'rellamada_72h': bool(pd.notna(r._gap) and r._gap <= 72), 'rellamada_7d': bool(pd.notna(r._gap) and r._gap <= 168),
        'lat': lat, 'lon': lon, 'medico': medico(r.medico),
        'triage_motivo': r.triage_motivo if isinstance(r.triage_motivo, str) else None, 'conc_motivo': r.conc_motivo,
        'c_triage': int(pd.notna(r.triage)), 'c_edad': int(pd.notna(r.edad)), 'c_tipo': int(pd.notna(r.tipo)),
        'c_pa': int(pd.notna(r.pas)), 'c_fc': int(pd.notna(r.fc)), 'c_fr': int(pd.notna(r.fr)), 'c_sat': int(pd.notna(r.sat)),
        'c_hgt': int(pd.notna(r.hgt)), 'c_gcs': int(pd.notna(r.gcs)), 'c_salida': int(pd.notna(r.qtr2m)),
        'c_llegada': int(pd.notna(r.qtr3m)), 'c_traslado': int(pd.notna(r.traslado)), 'c_indicacion': int(pd.notna(r.indic)),
        'c_monitor': int(pd.notna(r.monitor)),
    })
json.dump({'rows': rows}, open('casos_all.json', 'w'), ensure_ascii=False, allow_nan=False)
v = d[d.excl == '']
print(d.groupby('fuente').excl.value_counts().to_dict())
print(v.groupby('fuente').desenlace.value_counts().to_string())
print(v.groupby('fuente').conc_motivo.value_counts(normalize=True).round(2).to_string())
print(v.groupby('fuente').concordancia.value_counts(normalize=True).round(2).to_string())
print(v.groupby('fuente').categoria.value_counts().to_string())
