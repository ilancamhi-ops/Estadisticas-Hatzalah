# Validación del triage sugerido (el que asignó Claude leyendo el motivo) con médicos.
# Los archivos que genera tienen motivos de llamada: quedan en la carpeta de trabajo, nunca en el repo.
#
# 1) Crear la muestra (desde la carpeta de trabajo, después de build_all.py):
#      python3 REPO/scripts/validacion_triage.py muestra 100
#    Escribe validacion_revisor_A.xlsx y validacion_revisor_B.xlsx (mismos casos, mismo orden aleatorio).
#    Cada médico completa la columna "triage" con R, A o V, solo leyendo motivo, edad y sexo, sin ver el triage despachado.
# 2) Calcular la concordancia cuando estén completos:
#      python3 REPO/scripts/validacion_triage.py kappa
import json, random, sys
import pandas as pd
ORDEN = {'R': 3, 'A': 2, 'V': 1}
LETRA = {'Rojo': 'R', 'Amarillo': 'A', 'Verde': 'V'}

def kappa(a, b, pesos=False):
    cats = [1, 2, 3]; n = len(a)
    w = (lambda i, j: 1 - abs(i - j) / 2) if pesos else (lambda i, j: float(i == j))
    po = sum(w(x, y) for x, y in zip(a, b)) / n
    pa = {c: sum(x == c for x in a) / n for c in cats}; pb = {c: sum(y == c for y in b) / n for c in cats}
    pe = sum(w(i, j) * pa[i] * pb[j] for i in cats for j in cats)
    return (po - pe) / (1 - pe) if pe < 1 else float('nan')

if sys.argv[1] == 'muestra':
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 100
    rows = [r for r in json.load(open('casos_all.json'))['rows'] if r['incluido'] and r['motivo'] and r['triage_motivo']]
    random.seed(2027); m = random.sample(rows, min(n, len(rows)))
    df = pd.DataFrame([{'caso': i + 1, 'id': r['id'], 'edad': r['edad'], 'sexo': r['sexo'], 'motivo': r['motivo'], 'triage': ''} for i, r in enumerate(m)])
    for k in 'AB': df.to_excel(f'validacion_revisor_{k}.xlsx', index=False)
    print(f'{len(df)} casos en validacion_revisor_A.xlsx y validacion_revisor_B.xlsx')
else:
    claude = {r['id']: LETRA.get(r['triage_motivo']) for r in json.load(open('casos_all.json'))['rows']}
    A = pd.read_excel('validacion_revisor_A.xlsx'); B = pd.read_excel('validacion_revisor_B.xlsx')
    norm = lambda x: str(x).strip().upper()[:1] if pd.notna(x) else ''
    d = pd.DataFrame({'id': A['id'].astype(str), 'a': A['triage'].map(norm), 'b': B['triage'].map(norm)})
    d['c'] = d['id'].map(claude)
    d = d[d.a.isin(list(ORDEN)) & d.b.isin(list(ORDEN)) & d.c.isin(list(ORDEN))]
    num = {k: d[k].map(ORDEN).tolist() for k in 'abc'}
    print(f'Casos completos: {len(d)}')
    for x, y, t in [('a', 'b', 'Revisor A vs B'), ('a', 'c', 'Revisor A vs Claude'), ('b', 'c', 'Revisor B vs Claude')]:
        print(f'{t}: acuerdo {sum(p == q for p, q in zip(num[x], num[y])) / len(d):.0%}, kappa {kappa(num[x], num[y]):.2f}, kappa ponderado {kappa(num[x], num[y], True):.2f}')
    cons = d[d.a == d.b]
    print(f'Casos con acuerdo A=B: {len(cons)}; Claude coincide con ese consenso en {(cons.c == cons.a).mean():.0%}')
    print('Guía: kappa >0,6 bueno; >0,8 muy bueno. Los casos donde ambos revisores difieren de Claude, revisarlos juntos.')
