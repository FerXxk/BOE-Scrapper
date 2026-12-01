"""
Lectura de boletines provinciales (BOP) y autonómicos.

Cada tipo de fuente (ver fuentes_bop.py) tiene un "lector" que devuelve la
lista de anuncios del periodo como objetos Anuncio. Después, un paso común
filtra por palabras clave y, si hace falta, abre el texto de los anuncios.

Tipos de fuente:
  anuncios  feed RSS/Atom con un elemento por anuncio
  boletin   feed RSS/Atom con un elemento por boletín; se abren sus PDF
  html      página HTML con la lista de anuncios (selectores CSS)
  json      API JSON con la lista de anuncios
  pdf_dia   un PDF con el boletín completo de cada día
  pdf_numerado  PDF completo cuya URL lleva el nº de boletín (se deduce)
  saga      buscador AJAX de la plataforma SAGA (León)
  ourense   API propia del BOP de Ourense
"""
from __future__ import annotations

import calendar
import hashlib
import json
from html import unescape as html_unescape
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import feedparser
import requests
from bs4 import BeautifulSoup

from .comun import Filtro, Http, Resultado, limpiar_html, log, normalizar

MADRID = ZoneInfo("Europe/Madrid")

# Si el título de un anuncio no basta, solo se abre su texto cuando huele a
# empleo público; así no se descargan cientos de anuncios de tasas, padrones…
_RE_EMPLEO = re.compile(
    normalizar(
        r"plaza|convocatoria|oposici|concurso|proceso selectivo|seleccion|bases|bolsa|"
        r"personal|empleo|funcionari|laboral|tribunal|admitid|aspirantes|oferta de empleo|"
        r"provision|puesto|nombramiento|interin|plantilla|cuerpo|recurso|emplazamiento"
    )
)

# Fechas dentro de enlaces o identificadores:
#   01-12-2026 (Ávila) · /2026/diciembre/01/ (Valladolid) · /2026/12/01/, 20261201 (BOCM, Bizkaia)
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_RE_FECHA_ES = re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])[/_-](0[1-9]|1[0-2])[/_-](20\d{2})(?!\d)")
_RE_FECHA_MES = re.compile(r"(20\d{2})/(" + "|".join(_MESES) + r")/(0[1-9]|[12]\d|3[01])(?!\d)")
_RE_FECHA_ISO = re.compile(r"(?<!\d)(20\d{2})[/_-]?(0[1-9]|1[0-2])[/_-]?(0[1-9]|[12]\d|3[01])(?!\d)")


@dataclass
class Anuncio:
    fecha: date | None
    titulo: str
    enlace: str = ""
    resumen: str = ""
    seccion: str = ""
    clave: str = ""              # para reconocerlo en vistos.json
    abrir: str = ""              # "" | "portada" (seguir sus PDF) | "pdf" (boletín entero)
                                 # | "sumario" (buscar en el propio resumen, que es la página entera)


# ---------------------------------------------------------------- utilidades

def _fecha_de_texto(*textos: str) -> date | None:
    for texto in textos:
        texto = texto or ""
        if m := _RE_FECHA_ES.search(texto):
            return _valida(int(m[3]), int(m[2]), int(m[1]))
        if m := _RE_FECHA_MES.search(texto.lower()):
            return _valida(int(m[1]), _MESES.index(m[2]) + 1, int(m[3]))
        if m := _RE_FECHA_ISO.search(texto):
            return _valida(int(m[1]), int(m[2]), int(m[3]))
    return None


def _valida(a: int, m: int, d: int) -> date | None:
    try:
        return date(a, m, d)
    except ValueError:
        return None


def _dias(desde: date, hasta: date):
    d = desde
    while d <= hasta:
        yield d
        d += timedelta(days=1)


def _formatear(plantilla, dia: date | None, pagina: int = 1, numero: int | None = None):
    """Rellena {0:%d-%m-%Y} con la fecha, {pagina} y {numero}; deja intacto lo que no lleva llaves."""
    if isinstance(plantilla, dict):
        return {k: _formatear(v, dia, pagina, numero) for k, v in plantilla.items()}
    if isinstance(plantilla, str) and "{" in plantilla:
        return plantilla.format(dia or date.today(), pagina=pagina, numero=numero)
    return plantilla


def _pedir(http: Http, fuente: dict, url: str, dia: date | None = None, accept: str = "*/*",
           pagina: int = 1, datos_fijos: bool = False, numero: int | None = None) -> requests.Response:
    datos = None if datos_fijos else fuente.get("datos")
    if not datos_fijos:
        url, datos = _formatear(url, dia, pagina, numero), _formatear(datos, dia, pagina, numero)
    cabeceras = {"Accept": accept, **fuente.get("cabeceras", {})}
    if fuente.get("metodo", "GET").upper() == "POST" and not datos_fijos:
        r = http.sesion.post(url, data=datos, headers=cabeceras, timeout=fuente.get("timeout") or http.timeout)
    else:
        r = http.sesion.get(url, headers=cabeceras, timeout=fuente.get("timeout") or http.timeout)
    r.raise_for_status()
    if enc := fuente.get("encoding"):
        r.encoding = enc
    elif not r.encoding or r.encoding.lower() == "iso-8859-1":
        r.encoding = r.apparent_encoding
    return r


def _texto_css(nodo, selector: str | None) -> str:
    if not selector:
        return ""
    el = nodo.select_one(selector)
    return limpiar_html(el.get_text(" ")) if el else ""


# ------------------------------------------------------------------ lectores

def _leer_feed(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    r = _pedir(http, fuente, fuente["url"], accept="application/rss+xml, application/atom+xml, application/xml, */*")
    feed = feedparser.parse(r.content)
    if not feed.entries:
        raise ValueError("feed vacío o no válido")
    por_boletin = fuente["tipo"] == "boletin"
    anuncios = []
    for e in feed.entries:
        f = None
        for clave in ("published_parsed", "updated_parsed"):
            if t := e.get(clave):  # feedparser la da en UTC: 00:00+01:00 sería el día anterior
                f = datetime.fromtimestamp(calendar.timegm(t), timezone.utc).astimezone(MADRID).date()
                break
        f = f or _fecha_de_texto(e.get("link", ""), e.get("id", ""), e.get("published", ""), e.get("title", ""))
        if por_boletin and not f:
            continue  # boletines enteros sin fecha: no sabemos si son de este periodo
        titulo = limpiar_html(e.get("title", ""))
        resumen = limpiar_html(e.get("summary", ""))
        seccion = limpiar_html(", ".join(t.get("term", "") for t in e.get("tags", [])[:2]))
        if fuente.get("asunto_en_resumen") and resumen:
            # El título es solo el organismo; el asunto real va en el resumen.
            seccion, titulo = titulo, resumen
        anuncios.append(Anuncio(
            fecha=f, titulo=titulo, resumen=resumen, seccion=seccion, enlace=e.get("link", ""),
            clave=e.get("id") or e.get("link") or titulo, abrir="portada" if por_boletin else "",
        ))
    return anuncios


def _enlace_siguiente(item, patron: re.Pattern):
    """Primer <a> después del item cuyo href cumple el patrón (para listas sin contenedor por anuncio)."""
    for el in item.find_all_next("a", limit=8):
        if patron.search(el.get("href", "")):
            return el
    return None


def _leer_html(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    """
    Página con la lista de anuncios. Opciones de la fuente:
      url / metodo / datos   la URL puede llevar {0:%d-%m-%Y} (un día cada vez), {pagina} y {numero}
      ultimo                 {"url", "regex", "atras"}: lee el nº del último boletín con la regex
                             (grupo 1) y recorre {numero} desde ahí hacia atrás "atras" boletines
      seguir                 regex (o lista) del enlace a seguir antes de leer; si tiene un grupo
                             se usa el grupo 1. Puede llevar la fecha ({0:%d-%m-%Y}), pero entonces
                             no puede usar cuantificadores {n}.
      item                   selector CSS de cada anuncio
      titulo / organismo / resumen / enlace   selectores dentro del item
      atributo_titulo        coger el título de un atributo del enlace (p. ej. "title")
      enlace_siguiente       regex del href del primer <a> después del item
      base_enlace            base para resolver enlaces relativos (admite fecha)
      pagina_entera          True: toda la página es un único "anuncio" y se busca en su texto
      abrir_pdf              con pagina_entera: en vez del texto de la página, se descarga el
                             PDF enlazado (pdf_selector o pdf_patron) y se busca dentro
    """
    texto_cfg = fuente["url"] + str(fuente.get("datos", "")) + str(fuente.get("seguir", ""))
    por_dia = "{0" in texto_cfg
    paginado = "{pagina" in texto_cfg
    patron_sig = re.compile(fuente["enlace_siguiente"]) if fuente.get("enlace_siguiente") else None

    if ult := fuente.get("ultimo"):
        r = _pedir(http, fuente, ult["url"], datos_fijos=True)
        m = re.search(ult["regex"], r.text)
        if not m:
            raise ValueError("no se encontró el número del último boletín")
        n = int(m.group(1))
        tandas = [(None, k) for k in range(n, max(n - ult.get("atras", 3), 0), -1)]
    else:
        tandas = [(d, None) for d in (list(_dias(desde, hasta)) if por_dia else [None])]

    anuncios = []
    for dia, numero in tandas:
        for pagina in range(1, (fuente.get("max_paginas", 10) if paginado else 1) + 1):
            try:
                r = _pedir(http, fuente, fuente["url"], dia, pagina=pagina, numero=numero)
                seguir = fuente.get("seguir") or []
                for patron in [seguir] if isinstance(seguir, str) else seguir:
                    # Solo se rellena la fecha si la lleva: si no, los {4} de la regex romperían format()
                    m = re.search(_formatear(patron, dia) if "{0" in patron else patron, r.text)
                    if not m:
                        r = None
                        break  # ese día no hubo boletín
                    destino = m.group(1) if m.groups() else m.group(0)
                    r = _pedir(http, fuente, urljoin(r.url, html_unescape(destino)), datos_fijos=True)
                if r is None:
                    break
            except requests.HTTPError as e:
                codigo = e.response.status_code if e.response is not None else 0
                if (dia or numero) and (codigo == 404 or codigo >= 500):
                    break  # ese día no hubo boletín (algunos portales dan 500 en vez de 404)
                raise
            base = urljoin(r.url, _formatear(fuente["base_enlace"], dia)) if fuente.get("base_enlace") else r.url
            sopa = BeautifulSoup(r.text, "html.parser")

            if fuente.get("pagina_entera"):
                portada = fuente.get("web", r.url) if fuente.get("metodo", "GET").upper() == "POST" else r.url
                if fuente.get("pdf_selector"):
                    el = sopa.select_one(fuente["pdf_selector"])
                    pdf = urljoin(base, el["href"]) if el and el.get("href") else None
                else:
                    pdf = next((urljoin(base, a["href"]) for a in sopa.select("a[href]")
                                if re.search(fuente.get("pdf_patron", r"\.pdf"), a["href"], re.I)), None)
                f = dia or _fecha_de_texto(pdf or "", r.url)
                nombre = f"{fuente['boletin']}" + (f" del {f:%d/%m/%Y}" if f else "")
                if fuente.get("abrir_pdf"):
                    if pdf:
                        anuncios.append(Anuncio(fecha=f, titulo=f"{nombre} (boletín completo)",
                                                enlace=pdf, clave=f"{f}|{pdf}", abrir="pdf"))
                else:
                    cuerpo = sopa.select_one(fuente["item"]) if fuente.get("item") else sopa.body
                    texto = limpiar_html(cuerpo.get_text(" ")) if cuerpo else ""
                    if texto:
                        anuncios.append(Anuncio(fecha=f, titulo=f"Sumario {nombre}", resumen=texto,
                                                enlace=pdf or portada, clave=f"{f}|{r.url}", abrir="sumario"))
                break

            items = sopa.select(fuente["item"])
            for item in items:
                if patron_sig:
                    a = _enlace_siguiente(item, patron_sig)
                elif item.name == "a" and not fuente.get("enlace"):
                    a = item
                else:
                    a = item.select_one(fuente.get("enlace", "a[href]"))
                enlace = urljoin(base, a.get(fuente.get("atributo_enlace", "href"), "")) if a else ""
                if fuente.get("atributo_titulo") and a is not None:
                    titulo = limpiar_html(a.get(fuente["atributo_titulo"], "")) or limpiar_html(a.get_text(" "))
                elif fuente.get("titulo"):
                    titulo = _texto_css(item, fuente["titulo"])
                else:
                    titulo = limpiar_html(item.get_text(" "))
                if not titulo:
                    continue
                f = dia or _fecha_de_texto(enlace, r.url)
                anuncios.append(Anuncio(
                    fecha=f, titulo=titulo, resumen=_texto_css(item, fuente.get("resumen")),
                    seccion=_texto_css(item, fuente.get("organismo")), enlace=enlace,
                    clave=enlace or f"{f}|{titulo}",
                ))
            if not items:
                break
    return anuncios


def _campo(obj: dict, ruta: str):
    for parte in ruta.split("."):
        obj = obj.get(parte, {}) if isinstance(obj, dict) else {}
    return obj if obj != {} else ""


def _leer_json(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    c = fuente["campos"]
    anuncios, claves = [], set()
    for dia in _dias(desde, hasta):
        datos = _pedir(http, fuente, fuente["url"], dia, accept="application/json").json()
        for it in _campo(datos, fuente["lista"]) or []:
            f = _fecha_de_texto(str(_campo(it, c["fecha"]))) if c.get("fecha") else dia
            if f != dia:
                continue  # algunas API devuelven el último boletín si ese día no hubo
            clave = str(_campo(it, c.get("clave", c["titulo"])))
            if clave in claves:
                continue
            claves.add(clave)
            enlace = c.get("enlace", "").format(**{k: v for k, v in it.items() if isinstance(v, (str, int))})
            anuncios.append(Anuncio(
                fecha=f, titulo=limpiar_html(str(_campo(it, c["titulo"]))),
                resumen=limpiar_html(str(_campo(it, c["resumen"]))) if c.get("resumen") else "",
                seccion=limpiar_html(str(_campo(it, c["organismo"]))) if c.get("organismo") else "",
                enlace=enlace, clave=clave,
            ))
    return anuncios


def _leer_pdf_dia(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    """Un PDF con el boletín entero por día; se descarga en el paso común."""
    return [
        Anuncio(fecha=dia, titulo=f"{fuente['boletin']} del {dia:%d/%m/%Y} (boletín completo)",
                enlace=_formatear(fuente["url"], dia), clave=f"{dia}", abrir="pdf")
        for dia in _dias(desde, hasta) if dia.weekday() < 6
    ]


def _leer_pdf_numerado(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    """
    PDF del boletín completo cuya URL lleva la fecha y el nº de boletín (Alicante).
    El nº avanza uno por día laborable; se estima contando los días laborables del año
    y se prueba con peticiones HEAD alrededor de la estimación hasta dar con el bueno.
    """
    anuncios = []
    for dia in _dias(desde, hasta):
        if dia.weekday() >= 5:
            continue
        laborables = sum(1 for d in _dias(date(dia.year, 1, 1), dia) if d.weekday() < 5)
        # Festivos acumulados: ~2 a principios de año (1 y 6 de enero), ~10 en diciembre
        # (comprobado en 2026: nº 23 el 04/02 y nº 229 el 01/12).
        festivos = round(2 + 8 * dia.timetuple().tm_yday / 335)
        estimado = laborables - festivos
        candidatos = sorted(range(max(1, estimado - 12), estimado + 13), key=lambda n: abs(n - estimado))
        for n in candidatos:
            url = _formatear(fuente["url"], dia, numero=n)
            try:
                r = http.sesion.head(url, timeout=http.timeout, allow_redirects=True)
            except requests.RequestException:
                continue
            if r.status_code == 200:
                anuncios.append(Anuncio(
                    fecha=dia, titulo=f"{fuente['boletin']} nº {n} del {dia:%d/%m/%Y} (boletín completo)",
                    enlace=url, clave=url, abrir="pdf",
                ))
                break
    return anuncios


def _leer_saga(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    """
    Buscador de anuncios de la plataforma SAGA (León). La página de resultados lleva en
    su JavaScript unos 125 parámetros; se copian y se pide por AJAX cada día.
    """
    pagina = http.html(fuente["url"])
    i = pagina.find('"parametrosBase_')
    bloque = pagina[i : pagina.find("};", i)]
    params: dict[str, str] = {}
    for m in re.finditer(r"([A-Za-z0-9_]+)\s*:\s*(?:'([^']*)'|\"([^\"]*)\"|(true|false|[0-9]+))", bloque):
        params.setdefault(m[1], next(g for g in m.groups()[1:] if g is not None))
    if "urlAjax" not in params:
        raise ValueError("no se encontraron los parámetros del buscador")
    url_ajax = urljoin(fuente["url"], params["urlAjax"])
    cabeceras = {"X-Requested-With": "XMLHttpRequest", "Referer": fuente["url"]}

    anuncios = []
    for dia in _dias(desde, hasta):
        ini = datetime(dia.year, dia.month, dia.day, tzinfo=MADRID).astimezone(timezone.utc)
        fin = ini + timedelta(days=1) - timedelta(milliseconds=1)
        for pag in range(1, 11):
            datos = {**params, "desde": ini.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                     "hasta": fin.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                     "formatterOrigen": "JSON", "forma_listar": "busqueda", "page": str(pag)}
            r = http.sesion.post(url_ajax, data=datos, headers=cabeceras, timeout=http.timeout)
            r.raise_for_status()
            # El "JSON" son objetos separados por comas, sin corchetes (el modo HTML da error 500);
            # los días sin boletín devuelve una página de error. Se leen los objetos uno a uno.
            items = []
            for bloque_json in re.findall(r"\{[^{}]*\}", r.text):
                try:
                    items.append(json.loads(bloque_json))
                except ValueError:
                    pass
            for it in items:
                enlace = urljoin(fuente["url"], it.get("linkElemento", ""))
                titulo = limpiar_html(it.get("tituloElemento", ""))
                anuncios.append(Anuncio(fecha=dia, titulo=titulo, enlace=enlace, clave=enlace or titulo))
            if len(items) < int(params.get("ResultadosPorPagina", 50) or 50):
                break
    return anuncios


def _leer_ourense(fuente: dict, desde: date, hasta: date, http: Http) -> list[Anuncio]:
    anuncios = []
    for dia in _dias(desde, hasta):
        try:
            datos = http.get(fuente["url"].format(dia), accept="application/json").json()
        except (requests.RequestException, ValueError):
            continue
        for bloque in datos if isinstance(datos, list) else [datos]:
            boletin = (bloque or {}).get("boletin") or {}
            for ed in boletin.get("edictos", []):
                titulo = (ed.get("sumarioCas") or ed.get("sumario") or "").strip()
                anuncios.append(Anuncio(
                    fecha=dia, titulo=f"BOP nº {boletin.get('numeroBop', '')}: {titulo}",
                    resumen=ed.get("sumario", ""), seccion=(ed.get("seccion") or {}).get("nombre", ""),
                    clave=str(ed.get("id")),
                ))
    return anuncios


_LECTORES = {
    "anuncios": _leer_feed, "boletin": _leer_feed, "html": _leer_html,
    "json": _leer_json, "pdf_dia": _leer_pdf_dia, "ourense": _leer_ourense,
    "pdf_numerado": _leer_pdf_numerado, "saga": _leer_saga,
}


# ---------------------------------------------------------------- paso común

def _buscar_en_portada(fuente: dict, enlace: str, filtro: Filtro, http: Http) -> tuple[str, str] | None:
    """Abre la portada de un boletín, sigue sus PDF y busca dentro. Devuelve (url, extracto)."""
    pagina = http.html(enlace)
    patron = re.compile(fuente.get("pdf_patron", r"\.pdf"), re.I)
    pdfs = list(dict.fromkeys(
        urljoin(enlace, h) for h in re.findall(r'href="([^"#]+)"', pagina) if patron.search(h)
    ))
    for pdf in pdfs[:30]:
        try:
            if texto := filtro.en_texto(http.texto(pdf, max_paginas=300)):
                return pdf, texto
        except requests.RequestException as ex:
            log.debug("%s: no se pudo abrir %s (%s)", fuente["boletin"], pdf, ex)
    if not pdfs and (texto := filtro.en_texto(limpiar_html(pagina))):
        return enlace, texto
    return None


def _procesar(fuente: dict, anuncios: list[Anuncio], desde: date, hasta: date,
              filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]) -> tuple[list[Resultado], int]:
    puede_abrir = leer_texto and fuente.get("leer_texto", True)
    resultados, pendientes, revisados = [], [], 0

    def resultado(a: Anuncio, ident: str, motivo: str, extracto: str, enlace: str | None = None) -> Resultado:
        return Resultado(
            fuente=fuente["boletin"], fecha=f"{a.fecha:%d/%m/%Y}" if a.fecha else "", seccion=a.seccion,
            organismo="", titulo=a.titulo[:300] or "(sin título)", url=enlace or a.enlace or fuente.get("web", ""),
            id=ident, motivo=motivo, extracto=extracto,
        )

    # 1ª pasada: lo que se decide sin descargar nada
    for a in anuncios:
        if a.fecha and not (desde <= a.fecha <= hasta):
            continue
        revisados += 1
        ident = f"{fuente['boletin']}|" + hashlib.sha1(a.clave.encode("utf-8", "replace")).hexdigest()[:16]
        if ident in vistos:
            continue
        texto_feed = f"{a.titulo} {a.resumen}"
        if a.abrir == "sumario":
            # Página de sumario entera: se busca en su texto y se enseña el trozo que coincide
            if texto := filtro.en_texto(a.resumen, con_titulo=True):
                resultados.append(resultado(a, ident, "sumario", texto))
        elif a.abrir:
            if puede_abrir and a.enlace:
                pendientes.append((a, ident))
        elif filtro.en_titulo(texto_feed):
            extracto = a.resumen[:400] if a.resumen and a.resumen != a.titulo else ""
            resultados.append(resultado(a, ident, "título", extracto))
        elif a.resumen and (texto := filtro.en_texto(a.resumen)):
            resultados.append(resultado(a, ident, "texto", texto))
        elif puede_abrir and a.enlace and (fuente.get("titulos_genericos") or _RE_EMPLEO.search(normalizar(texto_feed))):
            pendientes.append((a, ident))

    # 2ª pasada: abrir los anuncios dudosos, 4 a la vez por boletín. Con un límite de
    # tiempo por boletín, para que un servidor lento no retrase toda la ejecución.
    limite = time.monotonic() + fuente.get("tiempo_max", 240)
    saltados = []

    def abrir(par):
        a, ident = par
        if time.monotonic() > limite:
            saltados.append(a.enlace)
            return None
        try:
            if a.abrir == "portada":
                if hallado := _buscar_en_portada(fuente, a.enlace, filtro, http):
                    return resultado(a, ident, "texto", hallado[1], hallado[0])
            elif texto := filtro.en_texto(http.texto(a.enlace, max_paginas=400 if a.abrir == "pdf" else 40)):
                return resultado(a, ident, "texto", texto)
        except requests.RequestException as ex:
            log.debug("%s: no se pudo abrir %s (%s)", fuente["boletin"], a.enlace, ex)
        return None

    if pendientes:
        with ThreadPoolExecutor(max_workers=4) as pool:
            resultados += [r for r in pool.map(abrir, pendientes) if r]
    if saltados:
        log.warning("%s: tiempo agotado, %d anuncio(s) sin abrir (el servidor va lento).",
                    fuente["boletin"], len(saltados))
    log.debug("%s: %d anuncios abiertos", fuente["boletin"], len(pendientes))
    return resultados, revisados


def buscar(
    fuentes: list[dict], desde: date, hasta: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]
) -> tuple[list[Resultado], list[str]]:
    """Lee todos los boletines en paralelo. Devuelve (resultados, errores)."""
    resultados: list[Resultado] = []
    errores: list[str] = []

    def leer(f):
        t0 = time.monotonic()
        anuncios = _LECTORES[f["tipo"]](f, desde, hasta, http)
        res, n = _procesar(f, anuncios, desde, hasta, filtro, http, leer_texto, vistos)
        return res, n, time.monotonic() - t0

    with ThreadPoolExecutor(max_workers=8) as pool:
        futuros = {pool.submit(leer, f): f for f in fuentes}
        for fut in as_completed(futuros):
            fuente = futuros[fut]
            try:
                res, n, segundos = fut.result()
            except Exception as e:  # un boletín roto no debe tumbar el resto
                msg = f"{fuente['boletin']}: {e.__class__.__name__}: {e}"[:200]
                errores.append(msg)
                log.warning("%s", msg)
                continue
            log.info("%s: %d anuncios revisados, %d coincidencias (%.0f s).", fuente["boletin"], n, len(res), segundos)
            resultados.extend(res)
    return resultados, errores
