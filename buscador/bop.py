"""Lectura de boletines provinciales (BOP) y autonómicos: feeds RSS/Atom y la API de Ourense."""
from __future__ import annotations

import calendar
import hashlib
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import feedparser
import requests

from .comun import Filtro, Http, Resultado, limpiar_html, log, normalizar

MADRID = ZoneInfo("Europe/Madrid")

# Si el título de un anuncio no basta, solo se abre su texto cuando huele a
# empleo público; así no se descargan cientos de anuncios de tasas, padrones…
_RE_EMPLEO = re.compile(
    normalizar(
        r"plaza|convocatoria|oposici|concurso|proceso selectivo|seleccion|bases|bolsa|"
        r"personal|empleo|funcionari|laboral|tribunal|admitid|aspirantes|oferta de empleo|"
        r"provision|puesto|nombramiento|interin|plantilla|cuerpo|"
        r"places|convocat|selecci|borsa"  # catalán
    )
)

# Fechas dentro de enlaces o identificadores:
#   01-12-2026 (Ávila) · /2026/diciembre/01/ (Valladolid) · /2026/12/01/, 20261201 (BOCM, Bizkaia)
_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
          "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_RE_FECHA_ES = re.compile(r"(?<!\d)(0[1-9]|[12]\d|3[01])[/_-](0[1-9]|1[0-2])[/_-](20\d{2})(?!\d)")
_RE_FECHA_MES = re.compile(r"(20\d{2})/(" + "|".join(_MESES) + r")/(0[1-9]|[12]\d|3[01])(?!\d)")
_RE_FECHA_ISO = re.compile(r"(?<!\d)(20\d{2})[/_-]?(0[1-9]|1[0-2])[/_-]?(0[1-9]|[12]\d|3[01])(?!\d)")


def _fecha(entry) -> date | None:
    """Fecha del anuncio en hora de Madrid; si el feed no la trae, se saca del enlace."""
    for clave in ("published_parsed", "updated_parsed"):
        t = entry.get(clave)
        if t:  # feedparser la devuelve en UTC: 00:00+01:00 sería el día anterior
            return datetime.fromtimestamp(calendar.timegm(t), timezone.utc).astimezone(MADRID).date()
    for texto in (entry.get("link", ""), entry.get("id", ""), entry.get("published", ""), entry.get("title", "")):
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


def _id(fuente: dict, clave: str) -> str:
    return f"{fuente['boletin']}|" + hashlib.sha1(clave.encode("utf-8", "replace")).hexdigest()[:16]


def _resultado(fuente, f, seccion, titulo, enlace, ident, motivo, extracto) -> Resultado:
    return Resultado(
        fuente=fuente["boletin"],
        fecha=f"{f:%d/%m/%Y}" if f else "",
        seccion=seccion,
        organismo="",
        titulo=titulo or "(sin título)",
        url=enlace or fuente.get("web", ""),
        id=ident,
        motivo=motivo,
        extracto=extracto,
    )


def _buscar_en_boletin(fuente: dict, enlace: str, filtro: Filtro, http: Http) -> tuple[str, str] | None:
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


def _leer_feed(fuente: dict, desde: date, hasta: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]):
    r = http.get(
        fuente["url"],
        accept="application/rss+xml, application/atom+xml, application/xml, */*",
        timeout=fuente.get("timeout"),
    )
    feed = feedparser.parse(r.content)
    if not feed.entries:
        raise ValueError("feed vacío o no válido")

    por_boletin = fuente["tipo"] == "boletin"
    puede_abrir = leer_texto and fuente.get("leer_texto", True)
    resultados, pendientes, revisados = [], [], 0

    # 1ª pasada: lo que se decide sin descargar nada (título y resumen del feed)
    for e in feed.entries:
        f = _fecha(e)
        if f and not (desde <= f <= hasta):
            continue
        if por_boletin and not f:
            continue  # boletines enteros sin fecha: no sabemos si son de este periodo
        revisados += 1
        titulo = limpiar_html(e.get("title", ""))
        resumen = limpiar_html(e.get("summary", ""))
        enlace = e.get("link", "")
        ident = _id(fuente, e.get("id") or enlace or titulo)
        if ident in vistos:
            continue
        seccion = limpiar_html(", ".join(t.get("term", "") for t in e.get("tags", [])[:2]))
        asunto = titulo
        if fuente.get("asunto_en_resumen") and resumen:
            # El título es solo el organismo; el asunto real va en el resumen.
            seccion, asunto = titulo, resumen[:300]
        item = (f, seccion, asunto, enlace, ident)

        if por_boletin:
            if puede_abrir and enlace:
                pendientes.append(item)
        elif filtro.en_titulo(f"{titulo} {resumen}"):
            extracto = resumen[:400] if resumen and resumen[:300] != asunto else ""
            resultados.append(_resultado(fuente, *item[:4], ident, "título", extracto))
        elif resumen and (texto := filtro.en_texto(resumen)):
            resultados.append(_resultado(fuente, *item[:4], ident, "texto", texto))
        elif (
            puede_abrir
            and enlace
            and (fuente.get("titulos_genericos") or _RE_EMPLEO.search(normalizar(f"{titulo} {resumen}")))
        ):
            pendientes.append(item)

    # 2ª pasada: abrir los anuncios dudosos, 4 a la vez por boletín
    def abrir(item):
        f, seccion, asunto, enlace, ident = item
        try:
            if por_boletin:
                if hallado := _buscar_en_boletin(fuente, enlace, filtro, http):
                    return _resultado(fuente, f, seccion, asunto, hallado[0], ident, "texto", hallado[1])
            elif texto := filtro.en_texto(http.texto(enlace)):
                return _resultado(fuente, f, seccion, asunto, enlace, ident, "texto", texto)
        except requests.RequestException as ex:
            log.debug("%s: no se pudo abrir %s (%s)", fuente["boletin"], enlace, ex)
        return None

    if pendientes:
        with ThreadPoolExecutor(max_workers=4) as pool:
            resultados += [r for r in pool.map(abrir, pendientes) if r]
    log.debug("%s: %d anuncios abiertos", fuente["boletin"], len(pendientes))
    return resultados, revisados


def _leer_ourense(fuente: dict, desde: date, hasta: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]):
    resultados, revisados = [], 0
    dia = desde
    while dia <= hasta:
        try:
            datos = http.get(fuente["url"].format(dia), accept="application/json").json()
        except (requests.RequestException, ValueError):
            datos = []
        for bloque in datos if isinstance(datos, list) else [datos]:
            boletin = (bloque or {}).get("boletin") or {}
            for ed in boletin.get("edictos", []):
                revisados += 1
                ident = _id(fuente, str(ed.get("id")))
                if ident in vistos:
                    continue
                titulo = (ed.get("sumarioCas") or ed.get("sumario") or "").strip()
                texto = f"{titulo} {ed.get('sumario', '')}"
                if filtro.en_titulo(texto):
                    seccion = (ed.get("seccion") or {}).get("nombre", "")
                    titulo_bop = f"BOP nº {boletin.get('numeroBop', '')}: {titulo}"
                    resultados.append(_resultado(fuente, dia, seccion, titulo_bop, "", ident, "título", ""))
        dia += timedelta(days=1)
    return resultados, revisados


_LECTORES = {"anuncios": _leer_feed, "boletin": _leer_feed, "ourense": _leer_ourense}


def buscar(
    fuentes: list[dict], desde: date, hasta: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]
) -> tuple[list[Resultado], list[str]]:
    """Lee todos los boletines en paralelo. Devuelve (resultados, errores)."""
    resultados: list[Resultado] = []
    errores: list[str] = []
    def leer(f):
        t0 = time.monotonic()
        res = _LECTORES[f["tipo"]](f, desde, hasta, filtro, http, leer_texto, vistos)
        return (*res, time.monotonic() - t0)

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
