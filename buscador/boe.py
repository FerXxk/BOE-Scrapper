"""Lectura del BOE mediante la API de datos abiertos (sumario diario)."""
from __future__ import annotations

import fnmatch
import re
from datetime import date
from typing import Iterator

import requests

from .comun import Filtro, Http, Resultado, limpiar_html, log

API = "https://www.boe.es/datosabiertos/api/boe/sumario/{:%Y%m%d}"


def _items(nodo) -> Iterator[dict]:
    """Recorre departamento -> (epigrafe ->) item. Cada nivel puede ser objeto o lista."""
    for n in nodo if isinstance(nodo, list) else [nodo]:
        if not isinstance(n, dict):
            continue
        if "titulo" in n:
            yield n
            continue
        for clave in ("epigrafe", "item"):
            if clave in n:
                yield from _items(n[clave])


_SUMARIOS: dict[date, dict | None] = {}


def sumario(dia: date, http: Http) -> dict | None:
    """Sumario del BOE de un día (None si ese día no hay BOE). Se guarda en memoria para
    no descargarlo dos veces (lo usan la búsqueda y el aviso de cambios en el temario)."""
    if dia not in _SUMARIOS:
        try:
            _SUMARIOS[dia] = http.get(API.format(dia), accept="application/json").json()
        except requests.HTTPError as e:
            if e.response is not None and e.response.status_code == 404:
                _SUMARIOS[dia] = None
            else:
                raise
    return _SUMARIOS[dia]


def disposiciones(datos: dict, secciones: list[str] | None = None) -> Iterator[tuple[dict, dict, dict]]:
    """Recorre el sumario: (sección, departamento, disposición)."""
    diarios = datos["data"]["sumario"]["diario"]
    for diario in diarios if isinstance(diarios, list) else [diarios]:
        secs = diario.get("seccion", [])
        for sec in secs if isinstance(secs, list) else [secs]:
            if secciones is not None and sec.get("codigo") not in secciones:
                continue
            deps = sec.get("departamento", [])
            for dep in deps if isinstance(deps, list) else [deps]:
                for it in _items(dep):
                    yield sec, dep, it


def _abrir_texto(departamento: str, patrones: list[str]) -> bool:
    return any(fnmatch.fnmatchcase(departamento, p) for p in patrones)


def buscar(
    dia: date,
    filtro: Filtro,
    http: Http,
    secciones: list[str],
    departamentos_texto: list[str],
    vistos: set[str],
) -> tuple[list[Resultado], int]:
    """Devuelve (resultados, nº de disposiciones revisadas) de un día."""
    datos = sumario(dia, http)
    if datos is None:
        log.info("BOE %s: no hay publicación (domingo o festivo).", f"{dia:%d/%m/%Y}")
        return [], 0

    resultados: list[Resultado] = []
    revisados = 0
    for sec, dep, it in disposiciones(datos, secciones):
        revisados += 1
        ident = it["identificador"]
        if ident in vistos:
            continue
        motivo, extracto = None, ""
        if filtro.en_titulo(it["titulo"]):
            motivo = "título"
        elif sec["codigo"] == "2B" and _abrir_texto(dep.get("nombre", ""), departamentos_texto):
            try:
                xml = http.get(it["url_xml"]).content.decode("utf-8", "replace")
                cuerpo = re.search(r"(?is)<texto>(.*?)</texto>", xml)
                extracto = filtro.en_texto(limpiar_html(cuerpo.group(1))) if cuerpo else None
                if extracto:
                    motivo = "texto"
            except requests.RequestException as e:
                log.warning("No se pudo leer %s: %s", ident, e)
        if motivo:
            pdf = it.get("url_pdf")
            resultados.append(
                Resultado(
                    fuente="BOE",
                    fecha=f"{dia:%d/%m/%Y}",
                    seccion=sec.get("nombre", ""),
                    organismo=dep.get("nombre", ""),
                    titulo=it["titulo"],
                    url=it.get("url_html", ""),
                    url_pdf=pdf.get("texto", "") if isinstance(pdf, dict) else (pdf or ""),
                    id=ident,
                    motivo=motivo,
                    extracto=extracto or "",
                )
            )
    log.info("BOE %s: %d disposiciones revisadas, %d coincidencias.", f"{dia:%d/%m/%Y}", revisados, len(resultados))
    return resultados, revisados
