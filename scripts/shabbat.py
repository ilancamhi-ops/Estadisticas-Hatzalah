# Shabbat en Santiago: desde encendido de velas (puesta de sol del viernes - 18 min)
# hasta salida (sol 8.5° bajo el horizonte el sábado). Zona horaria America/Santiago.
import datetime as dt
from zoneinfo import ZoneInfo
from astral import LocationInfo
from astral.sun import sun, dusk
TZ=ZoneInfo('America/Santiago')
LOC=LocationInfo('Santiago','Chile','America/Santiago',-33.45,-70.6667)
def ventana(fecha):
    # devuelve (inicio, fin) del Shabbat que contiene o sigue a la fecha dada
    d=fecha
    while d.weekday()!=4: d-=dt.timedelta(days=1)
    vie=sun(LOC.observer,date=d,tzinfo=TZ)['sunset']-dt.timedelta(minutes=18)
    sab=dusk(LOC.observer,date=d+dt.timedelta(days=1),tzinfo=TZ,depression=8.5)
    return vie,sab
def es_shabbat(local_dt):
    if local_dt is None: return False
    for k in (0,1,2):
        ini,fin=ventana(local_dt.date()-dt.timedelta(days=0))
        break
    ini,fin=ventana(local_dt.date())
    return ini<=local_dt<=fin
