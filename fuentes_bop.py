"""
Boletines provinciales y autonómicos que se pueden leer automáticamente.

Verificado el 01/12/2026. Solo 13 de los 52 boletines (50 provincias más
Ceuta y Melilla) publican un feed o API utilizable; el resto solo tienen
web HTML, PDF o alertas por correo (ver SIN_FEED al final).

Campos:
  provincia          nombre de la provincia (para PROVINCIAS en config.py)
  boletin            nombre que aparece en el informe
  url                feed RSS/Atom o API
  tipo               "anuncios"  -> un elemento por anuncio
                     "boletin"   -> un elemento por boletín entero; se abre
                                    el boletín para buscar dentro
                     "ourense"   -> API JSON propia del BOP de Ourense
  web                enlace de respaldo cuando el feed no trae enlaces
  titulos_genericos  True si el título no dice de qué trata el anuncio y
                     hay que abrirlo siempre
  asunto_en_resumen  True si el título es solo el organismo y el asunto
                     viene en el resumen
  pdf_patron         (tipo "boletin") qué enlaces de la portada son los PDF
  timeout            segundos de espera si el servidor es lento
  activo             False para no leerlo
"""

FUENTES_BOP: list[dict] = [
    # ---- Un elemento por anuncio -------------------------------------------
    {
        "provincia": "Badajoz",
        "boletin": "BOP Badajoz",
        "url": "https://www.dip-badajoz.es/canales/atom_xml_bop.php?c=1&u=1",
        "tipo": "anuncios",
        "web": "https://www.dip-badajoz.es/bop/",
    },
    {
        "provincia": "Barcelona",
        "boletin": "BOP Barcelona",
        "url": "https://bop.diba.cat/dades-obertes/butlleti-del-dia/feed",
        "tipo": "anuncios",
        "asunto_en_resumen": True,
        "timeout": 120,  # el servidor tarda en generar el feed
        # Cada página de anuncio tarda ~8 s y solo repite el resumen del feed,
        # que ya trae el asunto completo (en catalán): no merece la pena abrirlas.
        "leer_texto": False,
        "web": "https://bop.diba.cat/",
    },
    {
        "provincia": "Bizkaia",
        "boletin": "BOB Bizkaia",
        "url": "https://www.bizkaia.eus/lehendakaritza/Bao_bob/RSS/BT00_RSS_ES.XML",
        "tipo": "anuncios",
        "asunto_en_resumen": True,
        "web": "https://www.bizkaia.eus/es/bob",
    },
    {
        "provincia": "Ávila",
        "boletin": "BOP Ávila",
        "url": "https://www.diputacionavila.es/bop/rss.xml",
        "tipo": "anuncios",
        "asunto_en_resumen": True,
        "web": "https://www.diputacionavila.es/bop/",
    },
    {
        "provincia": "Madrid",
        "boletin": "BOCM Madrid",
        "url": "https://www.bocm.es/ultimo-boletin.xml",
        "tipo": "anuncios",
        "asunto_en_resumen": True,
        "web": "https://www.bocm.es/",
    },
    {
        "provincia": "Murcia",
        "boletin": "BORM Murcia",
        "url": "https://www.borm.es/rss/boletin.xml",
        "tipo": "anuncios",
        "web": "https://www.borm.es/",
    },
    {
        "provincia": "Valladolid",
        "boletin": "BOP Valladolid",
        "url": "https://bop.sede.diputaciondevalladolid.es/buscarenbop/-/resultado-busqueda/rss/last-bop",
        "tipo": "anuncios",
        "web": "https://bop.sede.diputaciondevalladolid.es/",
    },
    {
        # No hay feed del boletín completo: este es el de la sección 2.2
        # "Cursos, Oposiciones y Concursos". Sus elementos no traen enlace.
        "provincia": "Cantabria",
        "boletin": "BOC Cantabria",
        "url": "https://www.cantabria.es/o/BOC/feed/6802085",
        "tipo": "anuncios",
        "web": "https://boc.cantabria.es/boces/",
        "leer_texto": False,
    },
    {
        # API interna del portal, sin documentar: puede cambiar sin aviso.
        "provincia": "Ourense",
        "boletin": "BOP Ourense",
        "url": "https://bop.depourense.es/portalapi/api/boletin/getFecha/{:%Y%m%d}",
        "tipo": "ourense",
        "web": "https://bop.depourense.es/",
    },
    # ---- Un elemento por boletín: se abre el boletín y se busca dentro ------
    {
        "provincia": "Palencia",
        "boletin": "BOP Palencia",
        "url": "https://www.diputaciondepalencia.es/bop/feed",
        "tipo": "boletin",
        "pdf_patron": r"/system/files/bop/.*\.pdf",
        "web": "https://www.diputaciondepalencia.es/bop",
    },
    {
        "provincia": "Illes Balears",
        "boletin": "BOIB Illes Balears",
        "url": "https://www.caib.es/eboibfront/indexrss.do?lang=es",
        "tipo": "boletin",
        "pdf_patron": r"/eboibfront/pdf/es/",
        "web": "https://www.caib.es/eboibfront/",
    },
    {
        # Los enlaces del feed devuelven 404 (comprobado el 01/12/2026). Desactivado.
        "provincia": "Melilla",
        "boletin": "BOME Melilla",
        "url": "https://bomemelilla.es/rss",
        "tipo": "boletin",
        "web": "https://bomemelilla.es/",
        "activo": False,
    },
    {
        # El feed pesa ~50 MB (todo el histórico desde 2009) y el cortafuegos
        # de la Diputación bloquea la IP tras varias descargas. Desactivado.
        "provincia": "Guadalajara",
        "boletin": "BOP Guadalajara",
        "url": "https://boletin.dguadalajara.es/boletin/index.php?format=feed&type=rss",
        "tipo": "boletin",
        "web": "https://boletin.dguadalajara.es/",
        "activo": False,
    },
]

# Boletines sin feed ni API utilizable (comprobado el 01/12/2026).
SIN_FEED = {
    "Solo HTML o PDF": [
        "A Coruña", "Álava", "Albacete", "Almería", "Cáceres", "Cádiz", "Castellón",
        "Ciudad Real", "Córdoba", "Gipuzkoa", "Girona", "Granada", "Huelva", "Huesca",
        "Jaén", "León", "Lleida", "Málaga", "Las Palmas", "Pontevedra", "Salamanca",
        "Santa Cruz de Tenerife", "Segovia", "Sevilla", "Teruel", "Toledo", "Valencia",
        "Zamora", "Zaragoza", "Asturias", "Navarra", "La Rioja", "Ceuta",
    ],
    "Bloquean el acceso automático": ["Alicante (403)", "Tarragona (certificado TLS)"],
    "Portal no localizado": ["Burgos", "Cuenca", "Lugo"],
    "Feed vacío": ["Soria"],
}
