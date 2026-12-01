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
# Salida
# --------------------------------------------------------------------------

CARPETA_INFORMES = "informes"
ARCHIVO_VISTOS = "data/vistos.json"

# Segundos máximos por petición HTTP y pausa entre descargas de texto
# (para no saturar los servidores de los boletines).
TIMEOUT = 30
PAUSA_ENTRE_DESCARGAS = 0.3
