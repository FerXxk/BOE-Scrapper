"""
Boletines provinciales y autonómicos que se pueden leer automáticamente.

Verificado el 01/12/2026 sobre los 48 boletines en castellano (50 provincias
más Ceuta y Melilla, sin los cuatro catalanes): 44 activos. Los 4 que no se
pueden leer y por qué están en NO_LEIDOS, al final.

Campos comunes:
  provincia          nombre de la provincia (para PROVINCIAS en config.py)
  boletin            nombre que aparece en el informe
  url                feed, API o página. Puede llevar la fecha con formato
                     de Python, p. ej. {0:%d-%m-%Y}, y {pagina} si pagina
  tipo               "anuncios" feed RSS/Atom con un elemento por anuncio
                     "boletin"  feed con un elemento por boletín; se abren sus PDF
                     "html"     página con la lista de anuncios (selectores CSS)
                     "json"     API JSON con la lista de anuncios
                     "pdf_dia"  PDF del boletín completo de cada día
                     "pdf_numerado"  PDF completo con el nº de boletín en la URL (Alicante)
                     "saga"     buscador AJAX de la plataforma SAGA (León)
                     "ourense"  API JSON propia del BOP de Ourense
  metodo / datos     "POST" y el formulario a enviar (admite la fecha)
  cabeceras          cabeceras HTTP extra
  encoding           codificación si el servidor no la declara bien
  web                enlace de respaldo cuando no hay enlace al anuncio
  leer_texto         False para no abrir nunca los anuncios de este boletín
  timeout            segundos de espera si el servidor es lento
  activo             False para no leerlo

Feeds ("anuncios" / "boletin"):
  titulos_genericos  True si el título no dice de qué trata y hay que abrirlo siempre
  asunto_en_resumen  True si el título es solo el organismo y el asunto va en el resumen
  pdf_patron         qué enlaces de la portada del boletín son sus PDF

HTML ("html"), ver la documentación de buscador/bop.py::_leer_html:
  item, titulo, organismo, resumen, enlace   selectores CSS
  enlace_siguiente   regex del primer enlace después del item
  seguir             regex del enlace a seguir antes de leer la lista
  base_enlace        base para enlaces relativos
  pagina_entera      True para buscar en el texto de toda la página de sumario
  abrir_pdf          con pagina_entera: descargar el PDF enlazado (pdf_selector) y buscar dentro
  ultimo             leer el nº del último boletín y recorrer {numero} hacia atrás
  atributo_titulo    coger el título de un atributo del enlace (p. ej. "title")

JSON ("json"):
  lista              ruta a la lista de anuncios dentro de la respuesta
  campos             de dónde sale titulo, resumen, organismo, fecha, clave y enlace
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
    # ---- Sin feed: API JSON del portal -------------------------------------
    {
        "provincia": "Huelva",
        "boletin": "BOP Huelva",
        "tipo": "json",
        "url": "https://s2.diphuelva.es/lib/bope/anuncios_bop/ajaxAnuncios.php",
        "metodo": "POST",
        "datos": {"tipo": "1", "fecha": "{0:%Y-%m-%d}"},
        "lista": "Anuncios",
        "campos": {
            "titulo": "titulo", "organismo": "entidad_anunciante", "fecha": "fecha_publicacion",
            "clave": "id_anuncio", "enlace": "https://s2.diphuelva.es/portalweb/bope/anuncios/{documento}",
        },
        "web": "https://www.diphuelva.es/bop/",
    },
    {
        # El JSON trae el texto completo de cada anuncio (contenidoHtml).
        "provincia": "Cáceres",
        "boletin": "BOP Cáceres",
        "tipo": "json",
        "url": "https://bop.dip-caceres.es/bop/services/anuncios/fechaPublicacion?fechaPublic={0:%m/%d/%Y}",
        "lista": "data",
        "campos": {
            "titulo": "tituloAnuncio", "resumen": "contenidoHtml", "organismo": "nombreEntidad",
            "clave": "csv", "enlace": "https://bop.dip-caceres.es/bop/anuncio.html?csv={csv}",
        },
        "web": "https://bop.dip-caceres.es/",
    },
    # ---- Sin feed: lista de anuncios en HTML -------------------------------
    {
        "provincia": "Sevilla",
        "boletin": "BOP Sevilla",
        "tipo": "html",
        "url": "https://bopsevilla.dipusevilla.es/publica/consulta-de-bops/buscador/BOP-{0:%d-%m-%Y}/",
        "item": "li.elementoListado",
        "titulo": ".titulo_elemento",
        "organismo": ".campo_1",
        "web": "https://bopsevilla.dipusevilla.es/",
    },
    {
        "provincia": "Granada",
        "boletin": "BOP Granada",
        "tipo": "html",
        "url": "https://bop.dipgra.es/publica/consulta-de-bops/buscador/BOP-{0:%d-%m-%Y}/",
        "item": "li.elementoListado",
        "titulo": ".titulo_elemento",
        "organismo": ".campo_1",
        "web": "https://bop.dipgra.es/",
    },
    {
        "provincia": "Huesca",
        "boletin": "BOP Huesca",
        "tipo": "html",
        "url": "https://bop.dphuesca.es/publica/consulta-de-bops/buscador/BOP-{0:%d-%m-%Y}/",
        "item": "li.elementoListado",
        "titulo": ".titulo_elemento",
        "organismo": ".campo_1",
        "web": "https://bop.dphuesca.es/",
    },
    {
        "provincia": "Córdoba",
        "boletin": "BOP Córdoba",
        "tipo": "html",
        "url": "https://bop.dipucordoba.es/dia/{0:%d-%m-%Y}",
        "item": ".announcement",
        "enlace_siguiente": r"/visor-pdf/.*BOP-A-",
        "web": "https://bop.dipucordoba.es/",
    },
    {
        "provincia": "Jaén",
        "boletin": "BOP Jaén",
        "tipo": "html",
        "url": "https://bop.dipujaen.es/bop/{0:%d-%m-%Y}",
        "encoding": "iso-8859-1",
        "item": "article",
        "titulo": "p.edicto",
        "enlace": "a[href*=descargarws]",
        "web": "https://bop.dipujaen.es/",
    },
    {
        "provincia": "Toledo",
        "boletin": "BOP Toledo",
        "tipo": "html",
        "url": "https://bop.diputoledo.es/webEbop/ebopResumen.jsp?publication_date={0:%d/%m/%Y}&publication_date_to={0:%d/%m/%Y}",
        "item": "div.announce",
        "titulo": "li:-soup-contains('Resumen/Asunto')",
        "enlace": "a[href^=DocGet]",
        "web": "https://bop.diputoledo.es/webEbop/ebop.jsp",
    },
    {
        "provincia": "Salamanca",
        "boletin": "BOP Salamanca",
        "tipo": "html",
        "url": "https://sede.diputaciondesalamanca.gob.es/opencms/opencms/sede/BOP/index.jsp?fechaBoletin={0:%Y%m%d}",
        "item": "div[style*='40px']",
        "enlace": "a[href$='.pdf']",
        "web": "https://sede.diputaciondesalamanca.gob.es/opencms/opencms/sede/BOP/index.jsp",
    },
    {
        "provincia": "Soria",
        "boletin": "BOP Soria",
        "tipo": "html",
        "url": "https://bop.dipsoria.es/index.php/mod.boloficial/mem.listadodia/fecha.{0:%d-%m-%Y}",
        "seguir": r"/index\.php/mod\.boloficial/mem\.detalle/id\.\d+[^\"']*",
        "item": "div[style*='15px'] p.fec-f1",
        "enlace_siguiente": r"mod\.documentos/mem\.descargar",
        "web": "https://bop.dipsoria.es/",
    },
    {
        "provincia": "Burgos",
        "boletin": "BOP Burgos",
        "tipo": "html",
        # Solo http: el servidor no acepta TLS moderno.
        "url": "http://bopbur.diputaciondeburgos.es/hemeroteca/{0:%Y-%m-%d}",
        "seguir": r"/bopbur-\d{4}-\d+",
        "item": "li.bopbur-anuncio",
        "titulo": "p",
        "enlace": "p.bopbur-filefield-file a",
        "web": "http://bopbur.diputaciondeburgos.es/",
    },
    {
        "provincia": "Asturias",
        "boletin": "BOPA Asturias",
        "tipo": "html",
        "url": "https://miprincipado.asturias.es/bopa-sumario?p_p_id=pa_sede_bopa_web_portlet_SedeBopaSummaryWeb"
               "&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&p_r_p_summaryDate={0:%d}%2F{0:%m}%2F{0:%Y}"
               "&p_r_p_summaryIsSearch=false",
        "item": "dl",
        "titulo": "dt",
        "enlace": "dd a[href]",
        "web": "https://miprincipado.asturias.es/bopa",
    },
    {
        "provincia": "La Rioja",
        "boletin": "BOR La Rioja",
        "tipo": "html",
        "url": "https://web.larioja.org/bor-portada/bor?filtros=%7B%22fecha_publicacion%22%3A%7B%22desde%22%3A%22"
               "{0:%d}%2F{0:%m}%2F{0:%Y}%22%2C%22hasta%22%3A%22{0:%d}%2F{0:%m}%2F{0:%Y}%22%7D%2C%22type%22%3A"
               "%5B%22bor_anuncio%22%5D%7D&page={pagina}",
        "item": "li:has(h6)",
        "titulo": "p > a",
        "organismo": "h6",
        "enlace": "a[href*=boranuncio]",
        "web": "https://web.larioja.org/bor-portada/bor",
    },
    {
        "provincia": "Gipuzkoa",
        "boletin": "BOG Gipuzkoa",
        "tipo": "html",
        "url": "https://egoitza.gipuzkoa.eus/gao-bog/castell/bog/{0:%Y/%m/%d}/bc{0:%y%m%d}.htm",
        "encoding": "iso-8859-15",
        "item": "ul.anuncios > li",
        "titulo": "div.titulo_anuncio",
        "enlace": "div.enlace_html a",
        "web": "https://egoitza.gipuzkoa.eus/es/bog",
    },
    {
        # Títulos casi siempre en gallego ("bombeiro" ya está en las palabras de ejemplo).
        "provincia": "A Coruña",
        "boletin": "BOP A Coruña",
        "tipo": "html",
        "url": "https://bop.dacoruna.gal/bopportal/cambioBoletin?fechaInput={0:%d}%2F{0:%m}%2F{0:%Y}&lang=es_ES",
        "item": "div.bloqueAnuncio",
        "titulo": "p.resumenSumario",
        "organismo": "h3.tituloEdicto",
        "enlace": "a.enlaceHTML",
        "base_enlace": "https://bop.dacoruna.gal/bopportal/publicado/{0:%Y/%m/%d}/",
        "web": "https://bop.dacoruna.gal/bopportal/",
    },
    {
        "provincia": "Pontevedra",
        "boletin": "BOP Pontevedra",
        "tipo": "html",
        "url": "https://boppo.depo.gal/detalle/-/boppo/{0:%Y/%m/%d}",
        "item": "li:has(p.sumario)",
        "titulo": "p.sumario a",
        "organismo": "span.pub",
        "enlace": "p.sumario a",
        "web": "https://boppo.depo.gal/",
    },
    # ---- Sin feed: solo el último boletín (hay que ejecutarlo a diario) -----
    {
        "provincia": "Teruel",
        "boletin": "BOP Teruel",
        "tipo": "html",
        "url": "https://236ws.dpteruel.es/DPT/bopt.nsf/inicio.xsp",
        "item": "a.link_anuncio",
        "web": "https://236ws.dpteruel.es/DPT/bopt.nsf/inicio.xsp",
    },
    {
        "provincia": "Zamora",
        "boletin": "BOP Zamora",
        "tipo": "html",
        "url": "https://www.diputaciondezamora.es/opencms/servicios/BOP/bop/index.html",
        "seguir": r"/opencms/servicios/BOP/indice-bop/[0-9a-f-]{36}/",
        "item": "div#anuncio",
        "titulo": "div.text",
        "enlace": "a[href$='.pdf']",
        "web": "https://www.diputaciondezamora.es/opencms/servicios/BOP/bop/index.html",
    },
    {
        # El cortafuegos responde vacío en /botha/inicio/, pero esta página sí funciona.
        "provincia": "Álava",
        "boletin": "BOTHA Álava",
        "tipo": "html",
        "url": "https://www.araba.eus/botha/Inicio/SGBO5001.aspx?Idi=es",
        "item": "span[id$=lblAnuResumen]",
        "web": "https://www.araba.eus/botha/",
    },
    # ---- Sin feed: se busca en la página de sumario entera ------------------
    {
        # Solo el boletín del día (portada). La consulta por fecha (POST a
        # inc/xhr.php) y las páginas de cada anuncio están tras Cloudflare y
        # devuelven 403 a los scripts: se usa el resumen de la portada y no se
        # abren los anuncios (en el navegador los enlaces sí funcionan).
        "provincia": "Málaga",
        "boletin": "BOP Málaga",
        "tipo": "html",
        "url": "https://www.bopmalaga.es/",
        "item": "p.vista_edicto",
        "leer_texto": False,
        "web": "https://www.bopmalaga.es/",
    },
    {
        "provincia": "Cádiz",
        "boletin": "BOP Cádiz",
        "tipo": "html",
        "url": "https://www.bopcadiz.es/",
        "pagina_entera": True,
        "pdf_patron": r"\.boletines_pdf/.*/BOP\d+",
        "web": "https://www.bopcadiz.es/",
    },
    {
        "provincia": "Castellón",
        "boletin": "BOP Castellón",
        "tipo": "html",
        "url": "https://bop.dipcas.es/PortalBOP/",
        "item": "span.titulo4",
        "enlace_siguiente": r"descargarAnuncio",
        "web": "https://bop.dipcas.es/PortalBOP/",
    },
    {
        "provincia": "Zaragoza",
        "boletin": "BOP Zaragoza",
        "tipo": "html",
        "url": "https://bop.dpz.es/BOPZ/",
        "encoding": "iso-8859-1",
        "pagina_entera": True,
        "pdf_patron": r"^$",
        "web": "https://bop.dpz.es/BOPZ/",
    },
    {
        "provincia": "Albacete",
        "boletin": "BOP Albacete",
        "tipo": "html",
        "url": "https://bop.dipualba.es/",
        "item": "#resultadosbusquedabop",
        "pagina_entera": True,
        "pdf_patron": r"descargararchivopaginaBOP",
        "web": "https://bop.dipualba.es/",
    },
    {
        "provincia": "Lugo",
        "boletin": "BOP Lugo",
        "tipo": "html",
        "url": "https://deputacionlugo.gal/es/boletin-oficial-da-provincia-de-lugo/ultimo-bop",
        "pagina_entera": True,
        "pdf_patron": r"inline-files/\d{2}-\d{2}-\d{4}\.pdf",
        "web": "https://deputacionlugo.gal/es/boletin-oficial-da-provincia-de-lugo/ultimo-bop",
    },
    {
        "provincia": "Las Palmas",
        "boletin": "BOP Las Palmas",
        "tipo": "html",
        "url": "https://www.boplaspalmas.net/nbop2/sumario.php?codigopub=1&fecha_mas_reciente={0:%Y-%m-%d}",
        "pagina_entera": True,
        "web": "https://www.boplaspalmas.net/",
    },
    {
        "provincia": "Santa Cruz de Tenerife",
        "boletin": "BOP Santa Cruz de Tenerife",
        "tipo": "html",
        "url": "https://www.bopsantacruzdetenerife.es/bopsc2/sumario.php?codigopub=1&fecha_mas_reciente={0:%Y-%m-%d}",
        "pagina_entera": True,
        "web": "https://www.bopsantacruzdetenerife.es/",
    },
    # ---- Sin feed: varios pasos ---------------------------------------------
    {
        # Buscador AJAX de la plataforma SAGA: se copian los parámetros de la página.
        "provincia": "León",
        "boletin": "BOP León",
        "tipo": "saga",
        "url": "https://bop.dipuleon.es/publica/buscador-anuncios/resultados-anuncios/",
        "web": "https://bop.dipuleon.es/",
    },
    {
        # El nº de boletín es correlativo y puede haber ordinario y extraordinario
        # el mismo día: se leen los 3 últimos números.
        "provincia": "Navarra",
        "boletin": "BON Navarra",
        "tipo": "html",
        "ultimo": {"url": "https://bon.navarra.es/es/ultimo", "regex": r"BOLET[IÍ]N N[º°o]\.?\s*(\d+)", "atras": 3},
        "url": "https://bon.navarra.es/es/boletin/-/sumario/{0:%Y}/{numero}",
        "item": "a[href*='/anuncio/-/texto/']",
        "atributo_titulo": "title",
        # El atributo title ya trae el título oficial completo, y su servidor a veces
        # tarda más de un minuto por anuncio: no se abren los textos.
        "leer_texto": False,
        "web": "https://bon.navarra.es/es/ultimo",
    },
    {
        # Buscador por fecha -> ficha del boletín -> lista de anuncios en PDF.
        "provincia": "Cuenca",
        "boletin": "BOP Cuenca",
        "tipo": "html",
        "url": "https://www.dipucuenca.es/boletin1?p_p_id=as_asac_asset_search_AssetSearchInstancePortlet_INSTANCE_4WltI3x65yUH"
               "&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
               "&p_r_p_startDate={0:%d}%2F{0:%m}%2F{0:%Y}&p_r_p_endDate={0:%d}%2F{0:%m}%2F{0:%Y}",
        "seguir": r'href="([^"]*articleId=\d+)"',
        "item": "li.document-entry",
        "titulo": "span.title",
        "enlace": "a.document-pdf",
        "web": "https://www.dipucuenca.es/boletin1",
    },
    {
        # Buscador por fecha -> ficha del boletín -> PDF completo (no hay lista de anuncios).
        "provincia": "Segovia",
        "boletin": "BOP Segovia",
        "tipo": "html",
        "url": "https://www.dipsegovia.es/bop?p_p_id=as_asac_asset_search_AssetSearchInstancePortlet_INSTANCE_r0jAmqbO3Q75"
               "&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
               "&p_r_p_startDate={0:%d}%2F{0:%m}%2F{0:%Y}&p_r_p_endDate={0:%d}%2F{0:%m}%2F{0:%Y}",
        "seguir": r'href="([^"]*articleId=\d+)"',
        "pagina_entera": True,
        "abrir_pdf": True,
        "pdf_selector": "a.file-pdf",
        "web": "https://www.dipsegovia.es/bop",
    },
    {
        # Lista de documentos -> página de descarga -> PDF completo. Se elige por la
        # fecha del nombre (BOCCE_6674_01-12-2026); si ese día hay también un
        # extraordinario, se lee solo el primero de la lista.
        "provincia": "Ceuta",
        "boletin": "BOCCE Ceuta",
        "tipo": "html",
        "url": "https://www.ceuta.es/ceuta/bocce",
        "seguir": r'href="([^"]*jdownloads/viewdownload/[^"]+)">\s*BOCCE_[^_<]*_{0:%d-%m-%Y}',
        "pagina_entera": True,
        "abrir_pdf": True,
        "pdf_selector": "a.jd_download_url",
        "web": "https://www.ceuta.es/ceuta/bocce",
    },
    {
        # El portal responde 403, pero el PDF completo es público. Su URL lleva el
        # nº de boletín, que se deduce de los días laborables del año.
        "provincia": "Alicante",
        "boletin": "BOP Alicante",
        "tipo": "pdf_numerado",
        "url": "https://www.dip-alicante.es/bop2/pdftotal/{0:%Y}/{0:%m}/{0:%d}_{numero}/bop.pdf",
        "web": "https://www.dip-alicante.es/bop2/",
    },
    # ---- Sin feed: PDF del boletín completo de cada día ---------------------
    {
        # La lista HTML solo enseña 25 anuncios por página (con paginación JSF);
        # el PDF completo del día es más fiable.
        "provincia": "Valencia",
        "boletin": "BOP Valencia",
        "tipo": "pdf_dia",
        "url": "https://bop.dival.es/bop/downloads?boletinFecha={0:%d/%m/%Y}&lang=es",
        "web": "https://bop.dival.es/bop/?lang=es",
    },
]

# Boletines en castellano que todavía no se leen (comprobado el 01/12/2026).
NO_LEIDOS = {
    "Bloqueados": {
        "Almería": "todo dipalme.org responde con un desafío anti-bots (JavaScript + CAPTCHA)",
        "Ciudad Real": "certificado TLS incompleto en bop.dipucr.es; no se desactiva la verificación",
        "Guadalajara": "su feed pesa ~50 MB y el cortafuegos bloquea la IP (desactivado arriba)",
        "Melilla": "los enlaces de su feed devuelven 404 (desactivado arriba)",
    },
}

# Provincias de cada comunidad autónoma (para COMUNIDADES en config.py).
# Los nombres de provincia coinciden con el campo "provincia" de FUENTES_BOP.
COMUNIDADES = {
    "Andalucía": ["Almería", "Cádiz", "Córdoba", "Granada", "Huelva", "Jaén", "Málaga", "Sevilla"],
    "Aragón": ["Huesca", "Teruel", "Zaragoza"],
    "Asturias": ["Asturias"],
    "Illes Balears": ["Illes Balears"],
    "Canarias": ["Las Palmas", "Santa Cruz de Tenerife"],
    "Cantabria": ["Cantabria"],
    "Castilla y León": ["Ávila", "Burgos", "León", "Palencia", "Salamanca", "Segovia", "Soria",
                        "Valladolid", "Zamora"],
    "Castilla-La Mancha": ["Albacete", "Ciudad Real", "Cuenca", "Guadalajara", "Toledo"],
    "Cataluña": ["Barcelona", "Girona", "Lleida", "Tarragona"],
    "Comunitat Valenciana": ["Alicante", "Castellón", "Valencia"],
    "Extremadura": ["Badajoz", "Cáceres"],
    "Galicia": ["A Coruña", "Lugo", "Ourense", "Pontevedra"],
    "Madrid": ["Madrid"],
    "Murcia": ["Murcia"],
    "Navarra": ["Navarra"],
    "País Vasco": ["Álava", "Bizkaia", "Gipuzkoa"],
    "La Rioja": ["La Rioja"],
    "Ceuta": ["Ceuta"],
    "Melilla": ["Melilla"],
}

# Otros nombres con los que se puede escribir una comunidad o provincia en config.py.
# (Mayúsculas, tildes y guiones dan igual.)
ALIAS = {
    "principado de asturias": "Asturias",
    "baleares": "Illes Balears", "islas baleares": "Illes Balears",
    "castilla la mancha": "Castilla-La Mancha",
    "catalunya": "Cataluña",
    "comunidad valenciana": "Comunitat Valenciana", "valenciana": "Comunitat Valenciana",
    "pais valencia": "Comunitat Valenciana",
    "comunidad de madrid": "Madrid",
    "region de murcia": "Murcia",
    "comunidad foral de navarra": "Navarra",
    "euskadi": "País Vasco", "pais vasco": "País Vasco",
    # provincias
    "la coruna": "A Coruña", "coruna": "A Coruña",
    "araba": "Álava", "vizcaya": "Bizkaia", "guipuzcoa": "Gipuzkoa",
    "tenerife": "Santa Cruz de Tenerife", "gran canaria": "Las Palmas",
    "castellon de la plana": "Castellón", "castello": "Castellón",
    "alacant": "Alicante",
    "orense": "Ourense", "gerona": "Girona", "lerida": "Lleida",
    "oviedo": "Asturias", "santander": "Cantabria", "logrono": "La Rioja",
    "pamplona": "Navarra", "palma": "Illes Balears", "mallorca": "Illes Balears",
}

# Excluidos a propósito porque publican en catalán. Barcelona tiene un feed
# que funciona: https://bop.diba.cat/dades-obertes/butlleti-del-dia/feed
# (el asunto va en el resumen y el servidor es lento; timeout 120 s).
EXCLUIDOS_CATALAN = ["Barcelona", "Girona", "Lleida", "Tarragona"]
