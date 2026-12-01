"""Lectura de boletines provinciales (BOP) y autonómicos a partir de sus feeds RSS/Atom."""
from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime

import feedparser
import requests

from .comun import Filtro, Http, Resultado, limpiar_html, log, normalizar

# Si el título de un anuncio no basta, solo se abre su texto cuando huele a
# empleo público; así no se descargan cientos de anuncios de tasas, padrones…
_RE_EMPLEO = re.compile(
    normalizar(
        r"plaza|convocatoria|oposici|concurso|proceso selectivo|selecci[oó]n|bases|bolsa|"
        r"personal|empleo|funcionari|laboral|tribunal|admitid|aspirantes|oferta de empleo|"
        r"provisi[oó]n|puesto|nombramiento|interin|plantilla|cuerpo"
    )
)


def _fecha(entry) -> date | None:
    for clave in ("published_parsed", "updated_parsed"):
        t = entry.get(clave)
        if t:
            return datetime(*t[:6]).date()
    return None


def _id(fuente: dict, entry) -> str:
    base = entry.get("id") or entry.get("link") or entry.get("title", "")
    return f"{fuente['boletin']}|" + hashlib.sha1(base.encode("utf-8", "replace")).hexdigest()[:16]


def _leer_fuente(
    fuente: dict, desde: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]
) -> tuple[list[Resultado], int, str | None]:
    """Devuelve (resultados, nº anuncios revisados, error)."""
    try:
        r = http.get(fuente["url"], accept="application/rss+xml, application/atom+xml, application/xml, */*")
    except requests.RequestException as e:
        return [], 0, f"{fuente['boletin']}: {e.__class__.__name__}"
    feed = feedparser.parse(r.content)
    if feed.bozo and not feed.entries:
        return [], 0, f"{fuente['boletin']}: feed no válido"

    titulos_genericos = fuente.get("titulos_genericos", False)
    resultados: list[Resultado] = []
    revisados = 0
    for e in feed.entries:
        f = _fecha(e)
        if f and f < desde:
            continue
        revisados += 1
        ident = _id(fuente, e)
        if ident in vistos:
            continue
        titulo = limpiar_html(e.get("title", ""))
        resumen = limpiar_html(e.get("summary", ""))
        enlace = e.get("link", "")
        motivo, extracto = None, ""

        if filtro.en_titulo(f"{titulo} {resumen}"):
            motivo = "título"
            extracto = resumen[:400] if resumen and resumen != titulo else ""
        elif resumen and (texto := filtro.en_texto(resumen)):
            motivo, extracto = "texto", texto
        elif (
            leer_texto
            and fuente.get("leer_texto", True)
            and enlace
            and (titulos_genericos or _RE_EMPLEO.search(normalizar(f"{titulo} {resumen}")))
        ):
            try:
                texto = filtro.en_texto(http.texto(enlace))
                if texto:
                    motivo, extracto = "texto", texto
            except requests.RequestException as ex:
                log.debug("%s: no se pudo abrir %s (%s)", fuente["boletin"], enlace, ex)

        if motivo:
            resultados.append(
                Resultado(
                    fuente=fuente["boletin"],
                    fecha=f"{f:%d/%m/%Y}" if f else "",
                    seccion=", ".join(t.get("term", "") for t in e.get("tags", [])[:2]) or "Anuncios",
                    organismo=fuente["provincia"],
                    titulo=titulo or "(sin título)",
                    url=enlace,
                    id=ident,
                    motivo=motivo,
                    extracto=extracto,
                )
            )
    return resultados, revisados, None


def buscar(
    fuentes: list[dict], desde: date, filtro: Filtro, http: Http, leer_texto: bool, vistos: set[str]
) -> tuple[list[Resultado], list[str]]:
    """Lee todos los boletines en paralelo. Devuelve (resultados, errores)."""
    resultados: list[Resultado] = []
    errores: list[str] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futuros = {pool.submit(_leer_fuente, f, desde, filtro, http, leer_texto, vistos): f for f in fuentes}
        for fut in as_completed(futuros):
            fuente = futuros[fut]
            try:
                res, n, err = fut.result()
            except Exception as e:  # un boletín roto no debe tumbar el resto
                res, n, err = [], 0, f"{fuente['boletin']}: {e}"
            if err:
                errores.append(err)
                log.warning("%s", err)
            else:
                log.info("%s: %d anuncios revisados, %d coincidencias.", fuente["boletin"], n, len(res))
            resultados.extend(res)
    return resultados, errores
