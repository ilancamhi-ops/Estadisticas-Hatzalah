# Estadísticas Hatzalah Chile

Dashboard de los informes de rescate de Hatzalah Chile: formulario anterior (dic 2023 – sep 2026) y app (desde sep 2026).
Arriba a la izquierda se elige "Todos" (con filtro por año) o "Solo casos APP".

## Cómo verlo

Página: https://ilancamhi-ops.github.io/Estadisticas-Hatzalah/ (GitHub Pages).
También funciona sin internet: descarga el ZIP y abre `index.html`.

**Privacidad:** `data.js` solo trae resultados agregados (totales, porcentajes, promedios por comuna y por hexágono de ~1 km).
No incluye casos individuales, nombres, RUT, direcciones, fechas exactas ni motivos.
Las tablas caso a caso quedan fuera de esta versión pública. Los médicos de turno aparecen solo con iniciales.

## Secciones

1. Triage: concordancia del triage despachado con el triage sugerido (según motivo) y con la gravedad según desenlace.
2. Tiempos y cobertura: mapa por comuna o por hexágonos (~1 km), con filtro por color de triage.
3. Calidad del registro.
4. Pacientes: tipo de caso, edad, sexo y nuevos llamados.
5. Médico de turno (solo iniciales).
6. Shabbat.

Las definiciones están al pie de la página.

## Actualizar con un Excel nuevo

Requiere Python 3 con `pandas`, `openpyxl`, `astral` y `shapely`, y Node.js. Desde una carpeta de trabajo **fuera del repo**:

```bash
cp ruta/Informe_Rescates_app.xlsx data/rescates.xlsx            # app
cp ruta/Informes_Rescates_formulario.xlsx data2/rescates2024.xlsx  # formulario anterior
python3 REPO/scripts/geocode_all.py data/rescates.xlsx geo_app_por_fila.json   # ubica direcciones (OpenStreetMap, 1 consulta/s)
python3 REPO/scripts/build_all.py               # genera casos_all.json (sin datos personales)
node REPO/scripts/precompute.js casos_all.json  # calcula los resultados por vista (pub/calcs.json)
python3 REPO/scripts/make_public.py             # escribe REPO/data.js solo con agregados (usa iniciales_medicos.json, que no va al repo)
```

Los scripts esperan sus archivos auxiliares (`analyze.py`, `shabbat.py`, `triage_motivo.py`) en la misma carpeta de trabajo.

**Triage sugerido:** se asignó caso a caso leyendo el motivo de llamada (`scripts/triage_motivo.py`).
Para el formulario anterior está en `scripts/triage2024.txt` (una letra por fila). Los casos nuevos quedan como "Sin datos" hasta agregarlos.
