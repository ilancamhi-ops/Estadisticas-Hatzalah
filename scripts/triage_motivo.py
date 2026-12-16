# Triage esperado según el motivo de llamada (juicio clínico de Claude, caso a caso).
# R = Rojo (riesgo vital inmediato: PCR, inconsciencia, disnea grave/desaturación severa,
#     dolor torácico tipo SCA, signos focales/ACV, convulsión, vía aérea, trauma de alta energía, shock).
# A = Amarillo (potencialmente grave: síncope recuperado, caída con TEC o en adulto mayor,
#     disnea moderada, HTA/hipotensión sintomática, dolor abdominal agudo, decaimiento en adulto mayor).
# V = Verde (lesión menor o síntomas leves sin signos de alarma en el motivo).
ESPERADO = {
'528':'V','531':'V','540':'R','554':'A','560':'A','568':'A','569':'R','576':'R','577':'A','586':'A',
'587':'V','588':'V','589':'A','593':'R','597':'R','598':'R','602':'V','609':'A','611':'V','612':'A',
'619':'A','621':'A','622':'A','627':'A','630':'R','631':'A','643':'R','644':'V','655':'R','656':'R',
'658':'A','659':'A','665':'A','667':'A','678':'A','689':'A','697':'A','698':'R','699':'A','700':'A',
'701':'A','717':'R','718':'A','719':'A','723':'R','724':'R','725':'R','726':'A','728':'A','736':'A',
'740':'A','741':'A','742':'A','743':'R','749':'R','752':'R','753':'R','756':'A','757':'A','761':'R',
'767':'R','769':'A','770':'R','771':'V','772':'A','774':'A','775':'A','779':'V','781':'A','782':'A',
'785':'R','786':'V','787':'A','790':'R','791':'A','793':'A','796':'R','798':'A','802':'A','804':'R',
'805':'A','813':'A','815':'R','823':'A','830':'A','831':'V','834':'A','849':'A','856':'V','857':'V',
'858':'A','859':'A','861':'R','863':'A','867':'A','871':'A','876':'V','879':'R','888':'R','893':'A',
'895':'R','896':'A','901':'A','903':'R','904':'A','906':'A','907':'A','909':'R','910':'V','915':'R',
'921':'V','922':'A','925':'A','926':'R','928':'R','930':'R','939':'V','940':'A','946':'A',
}
NOMBRE = {'R':'Rojo','A':'Amarillo','V':'Verde'}
