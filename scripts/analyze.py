import pandas as pd, numpy as np, re, json, sys, datetime as dt
import os
df=pd.read_excel(sys.argv[1],dtype=object)
C=df.columns
# Las columnas se leen por posición. Si el formulario cambia y una columna se mueve, los resultados salen mal sin error.
# Por eso: la primera vez se guardan los encabezados de las columnas usadas (columnas_<archivo>.json, en la carpeta de trabajo);
# las veces siguientes se comparan y el script se detiene si alguno cambió. Para aceptar el cambio: agregar --aceptar-columnas.
USADAS=sorted({int(i) for i in re.findall(r'\bg\((\d+)\)',open(__file__).read())})
huella={str(i):(str(C[i]) if i<len(C) else None) for i in USADAS}
fh='columnas_'+os.path.splitext(os.path.basename(sys.argv[1]))[0]+'.json'
if os.path.exists(fh) and '--aceptar-columnas' not in sys.argv:
    antes=json.load(open(fh))
    cambios=[f'columna {i}: antes "{antes.get(i)}", ahora "{huella[i]}"' for i in huella if i in antes and antes.get(i)!=huella[i]]  # columnas recién usadas no se comparan
    if cambios:
        sys.exit('ERROR: cambiaron columnas del Excel '+sys.argv[1]+':\n  '+'\n  '.join(cambios)+'\nRevisar analyze.py; si está bien, correr de nuevo con --aceptar-columnas.')
json.dump(huella,open(fh,'w'),ensure_ascii=False,indent=0)
g=lambda i: df.iloc[:,i]
def _edad(x):
    m=re.match(r'\s*(\d+(?:[.,]\d+)?)\s*(m|mes)?',str(x),re.I)
    if not m: return np.nan
    v=float(m.group(1).replace(',','.'))
    if m.group(2): v=0
    return v if v<=110 else np.nan
d=pd.DataFrame({
 'id':g(2).astype(str),'fecha':pd.to_datetime(g(7),errors='coerce'),'envio':pd.to_datetime(g(0),errors='coerce'),
 'qtr1':g(8),'qtr2':g(9),'qtr3':g(10),'qtr4':g(11),'qtr5':g(12),
 'traslado':g(13),'destino':g(14),'comuna':g(16),'lugar':g(18),'motivo':g(20),
 'nombre':g(21),'rut':g(24),'edad':g(22).map(_edad),'sexo':g(23),'triage':g(25),
 'impresion':g(28),'avdi':g(40),'piel_color':g(35),'piel_temp':g(36),'humedad':g(37),'pulso':g(39),
 'esfuerzo':g(33),'pa':g(43),'fc':pd.to_numeric(g(44),errors='coerce'),'fr':pd.to_numeric(g(45),errors='coerce'),
 'sat':pd.to_numeric(g(46),errors='coerce'),'hgt':pd.to_numeric(g(50),errors='coerce'),
 'gcs_o':pd.to_numeric(g(51),errors='coerce'),'gcs_v':pd.to_numeric(g(52),errors='coerce'),'gcs_m':pd.to_numeric(g(53),errors='coerce'),
 'cinc':g(54).astype(str)+g(55).astype(str)+g(56).astype(str),
 'tipo':g(100),'indic':g(141),'r1':g(5),'medico':g(159),'monitor':g(158),'qtrt':g(156),
 'historia':g(99),'pcr':g(119),'equipo':g(4).fillna('').astype(str)+'|'+g(5).fillna('').astype(str)+'|'+g(155).fillna('').astype(str)+'|'+g(3).fillna('').astype(str),'sintomas':g(123),
})
def tm(x):
    if isinstance(x,dt.time): return x.hour*60+x.minute+x.second/60
    if isinstance(x,dt.datetime): return x.hour*60+x.minute+x.second/60
    return np.nan
for k in ['qtr1','qtr2','qtr3','qtr4','qtr5']: d[k+'m']=d[k].map(tm)
def diff(a,b):
    x=d[b+'m']-d[a+'m']; return x.where(x>=-0.1, x+1440)
d['t_salida']=diff('qtr1','qtr2'); d['t_llegada']=diff('qtr1','qtr3'); d['t_amb']=diff('qtr1','qtr4'); d['t_escena']=diff('qtr3','qtr5')
d['t_amb_vs_r1']=d['qtr4m']-d['qtr3m']
txt=lambda s: str(s).lower() if pd.notna(s) else ''
# exclusions
d['excl']=''
for i,r in d.iterrows():
    m=txt(r.motivo)
    if re.search(r'\b(simulacro|test|prueba)\b',m) or 'prueba de indicaciones' in txt(r.indic): d.at[i,'excl']='prueba'
    elif pd.isna(r.motivo) and pd.isna(r.triage) and pd.isna(r.edad): d.at[i,'excl']='vacío'
# outcome
def outcome(r):
    t=txt(r.traslado); m=txt(r.indic)
    if 'pcr' in txt(r.motivo): return 'PCR'
    if 'avanzado' in t or 'avanzad' in m or 'help' in m or 'samu' in m: return 'Traslado móvil avanzado'
    if 'hatzalah' in t: return 'Traslado móvil Hatzalah'
    if 'propios' in t: return 'Traslado propios medios'
    if not m: return 'Sin registro'
    obs=any(k in m for k in ['observaci','obs en casa','domicilio','médico de cabecera','medico tratante','médico tratante','geriatra','pediatra','consultar','ambulatori','sin necesidad','compresión','paracetamol','prefieren mantener'])
    tras=any(k in m for k in [' su',' su ','urgenc','sapu','clinica','clínica','traslad','cas '])
    if re.search(r'traslado a su domicilio',m): tras=False
    if 'no requiere traslado' in m or 'sin traslado' in m: tras=False
    if 'si aument' in m or 'si persist' in m or 'si aparec' in m or 'ante cualquier' in m or 'en caso de' in m or 'si oc' in m or 'ante síntomas' in m:
        if obs: tras=False
    if 'se queda' in m and 'observ' in m: tras=False
    if 'hospitaliz' in m and 'esquema' in m: tras=True
    if tras: return 'Derivado a SU (medio no registrado)'
    if obs: return 'Observación / control ambulatorio'
    return 'Sin registro'
d['desenlace']=d.apply(outcome,axis=1)
# objective severity flags
def pas(x):
    m=re.match(r'\s*(\d{2,3})\s*/',str(x)); return float(m.group(1)) if m else np.nan
d['pas']=d.pa.map(pas)
d['gcs']=d.gcs_o+d.gcs_v+d.gcs_m
def flags(r):
    f=[]
    if r.pas<90: f.append('PAS<90')
    if r.pas>=180: f.append('PAS≥180')
    if r.fc>120: f.append('FC>120')
    if r.fc<50: f.append('FC<50')
    if r.fr>24: f.append('FR>24')
    if r.sat<92: f.append('SatO2<92')
    if r.gcs<15: f.append('GCS<15')
    a=txt(r.avdi)
    if a and 'alerta' not in a and 'no evaluado' not in a: f.append('AVDI alterado')
    if 'Positivo' in str(r.cinc): f.append('Cincinnati +')
    if r.hgt<70 or r.hgt>300: f.append('HGT alterado')
    if txt(r.esfuerzo) and 'normal' not in txt(r.esfuerzo): f.append('Esfuerzo resp.')
    if 'débil' in txt(r.pulso): f.append('Pulso débil')
    if 'diafor' in txt(r.humedad): f.append('Diaforesis')
    return f
d['alertas']=d.apply(flags,axis=1)
d['nflags']=d['alertas'].map(len)
d['tiene_sv']=d[['pas','fc','sat']].notna().any(axis=1)
args=[a for a in sys.argv[1:] if not a.startswith('--')]
d.to_pickle(args[1] if len(args)>1 else 'clean.pkl')
v=d[d.excl=='']
print('validos',len(v),'excl',d.excl.value_counts().to_dict())
print(v.desenlace.value_counts())
print(pd.crosstab(v.triage.fillna('Sin triage'),v.desenlace,margins=True))
print(v.groupby(v.triage.fillna('Sin'))[['nflags']].agg(['mean','count']))
print(pd.crosstab(v.triage.fillna('Sin'),v.nflags.clip(0,2)))
print(v.edad.describe()); print((v.edad>=65).mean(), (v.edad>=80).mean())
print(v.sexo.value_counts()); print(v.tipo.value_counts(dropna=False))
for k in ['t_salida','t_llegada','t_amb','t_escena','t_amb_vs_r1']: print(k, v[k].describe().round(1).to_dict())
print(v.groupby('triage').t_llegada.median())
print(v.fecha.min(), v.fecha.max())
print(v.fecha.dt.dayofweek.value_counts().sort_index().to_dict()); print((v.qtr1m//60).value_counts().sort_index().to_dict())
print(v.nombre.value_counts().head(8).to_dict())
print(v.tiene_sv.mean())
print(v.monitor.value_counts().head(5))
