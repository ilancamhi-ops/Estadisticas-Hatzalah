# Estadísticas Hatzalah Chile

Dashboard de los informes de rescate de Hatzalah Chile: formulario anterior (dic 2023 – sep 2026) y app (desde sep 2026).
Arriba a la izquierda se elige "Todos" (con filtro por año) o "Solo casos APP".

## Cómo verlo

Página: https://ilancamhi-ops.github.io/Estadisticas-Hatzalah/ (GitHub Pages).
También funciona sin internet: descarga el ZIP y abre `index.html`.

**Privacidad:** `data.js` solo trae resultados agregados (totales, porcentajes, promedios por comuna y por hexágono de ~1 km).
No incluye casos individuales, nombres, RUT, direcciones, fechas exactas ni motivos.
Las tablas caso a caso quedan fuera de esta versión pública. Los médicos de turno aparecen solo con un número (Médico 1, 2, 3…), sin orden.

## Secciones

1. Triage: concordancia del triage despachado con el triage sugerido (según motivo) y con la gravedad según desenlace.
2. Tiempos y cobertura: mapa por comuna o por hexágonos (~1 km), con filtro por color de triage.
3. Calidad del registro.
4. Pacientes: tipo de caso, edad, sexo y nuevos llamados.
5. Médico de turno (anónimo, con % a urgencia ajustado por tipo de caso).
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
python3 REPO/scripts/make_public.py             # escribe REPO/data.js solo con agregados y revisa la privacidad (verificar_publico.py)
```

Los scripts se corren desde la carpeta de trabajo y buscan sus archivos auxiliares en `REPO/scripts/`.

Archivos de la carpeta de trabajo (nunca al repo): `medicos_alias.json` (texto a buscar → nombre), `medicos_numero.json` (nombre → número; se crea solo),
`config_local.json` (`rescatista_excluir`, `contacto_email` para OpenStreetMap), `columnas_*.json` (se crean solos).

**Si el formulario cambia:** `build_all.py` se detiene si cambió el encabezado de alguna columna que usa. Revisar `analyze.py` y, si está bien, correr con `--aceptar-columnas`.

**Revisión de privacidad:** `make_public.py` corre `verificar_publico.py`, que se detiene si `data.js` trae campos de casos, RUT, emails, teléfonos o médicos con nombre, e informa los grupos del mapa con menos de 3 casos.

**Triage sugerido:** se asignó caso a caso leyendo el motivo de llamada (`scripts/triage_motivo.py`).
Para el formulario anterior está en `scripts/triage2024.txt` (una letra por fila). La primera vez que se corre `build_all.py` se convierte a `scripts/triage2024.json` (por n.º de rescate); subir ese archivo al repo y desde ahí se usa ese. Los casos nuevos quedan como "Sin datos" hasta agregarlos.

**Importante:** el triage sugerido lo asignó Claude leyendo el motivo y todavía no está validado por médicos. Para validarlo: `python3 REPO/scripts/validacion_triage.py muestra 100` (crea un Excel por revisor), y cuando estén completos `python3 REPO/scripts/validacion_triage.py kappa`.
