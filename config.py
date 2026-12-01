"""
Configuración de BOE-Scrapper.

Cambia aquí cuántos días mirar hacia atrás, qué palabras buscar y qué
boletines leer. Las expresiones son regex de Python y no distinguen
mayúsculas/minúsculas (ni tildes: "extincion" encuentra "extinción").

Las palabras que vienen de serie son un ejemplo para bomberos;
cámbialas por las del tema que quieras seguir.
"""

# Nombre del tema, para el título y el nombre del informe.
TEMA = "Bomberos"

# --------------------------------------------------------------------------
# Periodo
# --------------------------------------------------------------------------

# Cuántos días hacia atrás revisar (1 = solo hoy). Se puede sobrescribir
# con:  python main.py --dias 7
DIAS = 3

# --------------------------------------------------------------------------
# Palabras clave
# --------------------------------------------------------------------------

# Se buscan en el TÍTULO (y en el resumen, si el boletín lo trae).
# Si un boletín publica en otra lengua cooficial, añade también esas variantes.
PALABRAS_TITULO = [
    r"(?<![a-z])bombe(r|ir)",           # bombero/a/os y en gallego bombeiro/a/os
    r"(?<![a-z])suhiltzaile",           # euskera (Bizkaia, Álava, Gipuzkoa)
    r"extincion de incendios",
    r"prevencion y extincion",
    r"salvamento",
    r"proteccion civil",
    r"incendios forestales",
    r"servicios? de emergencias?",
    r"servizos? de emerxencias?",      # gallego
    r"consorcio .{0,40}(incendios|emergencias|bomberos)",
]

# Se buscan en el TEXTO COMPLETO de los anuncios cuyo título es genérico
# ("...para proveer varias plazas"). Más estrictas, porque el texto es largo.
PALABRAS_TEXTO = [
    r"(?<![a-z])bombe(r|ir)",
    r"extincion de incendios",
    r"salvamento y extincion",
]

# Palabras que descartan un resultado aunque coincida (p. ej. contratos de
# suministro que mencionan "extinción de incendios"). Déjalo vacío si no hace falta.
EXCLUIR = [
    r"suministro de",
    r"mantenimiento de (los )?(equipos|sistemas|instalaciones)",
]

# --------------------------------------------------------------------------
# BOE
# --------------------------------------------------------------------------

LEER_BOE = True

# Secciones del BOE a revisar:
#   "1"  Disposiciones generales (leyes, reales decretos, órdenes…)
#   "2A" Nombramientos           "2B" Oposiciones y concursos
#   "3"  Otras disposiciones     "5A"/"5B" Anuncios
SECCIONES_BOE = ["1", "2B", "3"]

# En II.B (oposiciones) los anuncios de estos departamentos tienen títulos
# genéricos, así que se abre su texto completo para buscar PALABRAS_TEXTO.
# Admite comodines tipo "COMUNIDAD*".
BOE_DEPARTAMENTOS_TEXTO_COMPLETO = ["ADMINISTRACIÓN LOCAL", "COMUNIDAD*", "CIUDAD*"]

# --------------------------------------------------------------------------
# Boletines provinciales (BOP) y autonómicos uniprovinciales
# --------------------------------------------------------------------------

LEER_BOP = True

# Qué boletines provinciales leer, por comunidad autónoma y/o por provincia.
# Se suman: COMUNIDADES = ["Andalucía"] y PROVINCIAS = ["Madrid"] lee las 8
# provincias andaluzas más Madrid. Si los dos están vacíos, se leen todas.
# Mayúsculas, tildes y guiones dan igual, y se admiten nombres alternativos
# ("Euskadi", "Comunidad Valenciana", "Baleares", "Vizcaya", "La Coruña"…).
# La lista de comunidades y sus provincias está en fuentes_bop.py (COMUNIDADES).
# Esto solo afecta a los BOP: el BOE es nacional y se sigue leyendo entero
# (para no leerlo, pon LEER_BOE = False).
#
# Ejemplos:
#   COMUNIDADES = ["Andalucía", "Extremadura"]
#   PROVINCIAS = ["Toledo", "Madrid"]
COMUNIDADES: list[str] = []
PROVINCIAS: list[str] = []

# Comunidades cuyos boletines no se leen nunca, aunque estén en las listas de
# arriba. Por defecto, las de lengua cooficial propia (además de Cataluña, que
# ya no está en fuentes_bop.py): en sus oposiciones se suele exigir o puntuar
# el gallego o el euskera. Para leerlas, quítalas de la lista.
# Navarra no está: su boletín (BON) se publica en castellano.
EXCLUIR_COMUNIDADES = ["Galicia", "País Vasco"]

# Abrir la página de cada anuncio de BOP para buscar en el texto completo
# cuando el título no basta. Es más lento (una descarga por anuncio), pero
# sin esto se pierden muchas plazas con título genérico.
BOP_LEER_TEXTO = True

# --------------------------------------------------------------------------
# Análisis para opositores
# --------------------------------------------------------------------------

# Sistemas de acceso que no interesan a quien se presenta desde fuera. Los
# resultados de estos sistemas no salen en el informe principal: se listan
# plegados al final ("Ocultados") por si quieres echarles un vistazo.
# Si un anuncio convoca varios grupos y alguno es de acceso libre, se muestra.
# Para verlo todo, deja la lista vacía (OCULTAR_SISTEMAS = []) o ejecuta con
# --sin-ocultar. Valores posibles: "Promoción interna", "Libre designación",
# "Traslado / movilidad", "Interinidad / bolsa", "Acceso libre".
OCULTAR_SISTEMAS = ["Promoción interna", "Libre designación", "Traslado / movilidad"]

# Seguimiento de convocatorias: agrupa los anuncios de un mismo proceso
# (mismo organismo y categoría) en una línea de tiempo que se guarda entre
# ejecuciones en este archivo. Además se genera informes/convocatorias.html
# con todas las convocatorias en seguimiento.
SEGUIMIENTO = True
ARCHIVO_SEGUIMIENTO = "data/convocatorias.json"

# --------------------------------------------------------------------------
# Aviso de cambios en el temario
# --------------------------------------------------------------------------

# Leyes de tu temario. El script avisa cuando el BOE publica una norma que las
# modifica o deroga, y te enlaza el texto vigente (legislación consolidada).
# El "id" es el que aparece en la dirección de la ley en el BOE:
#   https://www.boe.es/buscar/act.php?id=BOE-A-2015-10565  ->  "BOE-A-2015-10565"
# La lista que viene es un ejemplo para bomberos: cámbiala por la de tu convocatoria
# (cada convocatoria publica su temario en sus bases) y añade la normativa
# autonómica de emergencias y de bomberos de tu comunidad.
AVISO_TEMARIO = True
ARCHIVO_TEMARIO = "data/temario.json"
TEMARIO = [
    # Parte general
    {"id": "BOE-A-1978-31229", "nombre": "Constitución Española"},
    {"id": "BOE-A-2015-10565", "nombre": "Ley 39/2015, del Procedimiento Administrativo Común"},
    {"id": "BOE-A-2015-10566", "nombre": "Ley 40/2015, de Régimen Jurídico del Sector Público"},
    {"id": "BOE-A-1985-5392", "nombre": "Ley 7/1985, de Bases del Régimen Local"},
    {"id": "BOE-A-1986-9865", "nombre": "RDL 781/1986, texto refundido de Régimen Local"},
    {"id": "BOE-A-2015-11719", "nombre": "RDL 5/2015, Estatuto Básico del Empleado Público"},
    {"id": "BOE-A-2007-6115", "nombre": "LO 3/2007, para la igualdad efectiva de mujeres y hombres"},
    {"id": "BOE-A-2018-16673", "nombre": "LO 3/2018, de Protección de Datos Personales"},
    {"id": "BOE-A-1995-24292", "nombre": "Ley 31/1995, de Prevención de Riesgos Laborales"},
    # Parte específica
    {"id": "BOE-A-2015-7730", "nombre": "Ley 17/2015, del Sistema Nacional de Protección Civil"},
    {"id": "BOE-A-2006-5515", "nombre": "RD 314/2006, Código Técnico de la Edificación (DB-SI)"},
    {"id": "BOE-A-2017-6606", "nombre": "RD 513/2017, Reglamento de instalaciones de protección contra incendios"},
    {"id": "BOE-A-2004-21216", "nombre": "RD 2267/2004, seguridad contra incendios en establecimientos industriales"},
    {"id": "BOE-A-2007-6237", "nombre": "RD 393/2007, Norma Básica de Autoprotección"},
    {"id": "BOE-A-2003-21339", "nombre": "Ley 43/2003, de Montes"},
    {"id": "BOE-A-2015-11722", "nombre": "RDL 6/2015, Ley de Tráfico y Seguridad Vial"},
]

# --------------------------------------------------------------------------
# Salida
# --------------------------------------------------------------------------

CARPETA_INFORMES = "informes"
ARCHIVO_VISTOS = "data/vistos.json"

# Segundos máximos por petición HTTP y pausa entre descargas de texto
# (para no saturar los servidores de los boletines).
TIMEOUT = 30
PAUSA_ENTRE_DESCARGAS = 0.3
