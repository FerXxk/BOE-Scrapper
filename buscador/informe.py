"""Generación del informe HTML."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from html import escape
from pathlib import Path

import re

from .comun import Resultado, normalizar

_CSS = """
body{font-family:Segoe UI,Arial,sans-serif;color:#222;max-width:920px;margin:16px auto;padding:0 12px}
h2{color:#b3261e;margin-bottom:4px} h3{margin:24px 0 6px;border-bottom:2px solid #b3261e;padding-bottom:4px}
.sub{color:#666;font-size:13px} table{border-collapse:collapse;width:100%}
td{border-bottom:1px solid #ddd;padding:10px 6px;vertical-align:top;font-size:14px}
.f{white-space:nowrap;color:#666;width:80px}.org{font-size:12px;color:#666;margin-bottom:3px}
.ext{font-size:13px;color:#444;background:#fff4e5;padding:6px;margin-top:6px;border-radius:4px}
.lnk{font-size:12px;margin-top:4px;color:#888} a{color:#0b57d0}
.err{font-size:12px;color:#8a5a00;background:#fff8e1;padding:8px;border-radius:4px;margin-top:24px}
"""


def _fila(r: Resultado) -> str:
    ext = f"<div class='ext'>{escape(r.extracto)}</div>" if r.extracto else ""
    pdf = f"<a href='{escape(r.url_pdf)}'>PDF</a> · " if r.url_pdf else ""
    org = " · ".join(x for x in (r.seccion, r.organismo) if x)
    return (
        f"<tr><td class='f'>{escape(r.fecha)}</td><td><div class='org'>{escape(org)}</div>"
        f"<a href='{escape(r.url)}'>{escape(r.titulo)}</a>{ext}"
        f"<div class='lnk'>{pdf}encontrado por {escape(r.motivo)}</div></td></tr>"
    )


def generar(
    resultados: list[Resultado], errores: list[str], carpeta: str, periodo: str, tema: str
) -> Path:
    """Escribe el informe HTML y devuelve su ruta."""
    grupos: dict[str, list[Resultado]] = defaultdict(list)
    for r in resultados:
        grupos[r.fuente].append(r)
    orden = sorted(grupos, key=lambda k: (k != "BOE", k))

    asunto = f"{tema} en boletines oficiales: {len(resultados)} novedad(es)"
    bloques = []
    for fuente in orden:
        filas = "\n".join(_fila(r) for r in sorted(grupos[fuente], key=lambda r: r.fecha, reverse=True))
        bloques.append(f"<h3>{escape(fuente)} ({len(grupos[fuente])})</h3><table>{filas}</table>")
    if not bloques:
        bloques.append(f"<p>Nada nuevo sobre {escape(tema.lower())} en este periodo.</p>")
    err = ""
    if errores:
        err = "<div class='err'><b>Boletines que no se pudieron leer:</b><br>" + "<br>".join(map(escape, errores)) + "</div>"

    html = (
        f"<html><head><meta charset='utf-8'><title>{escape(asunto)}</title><style>{_CSS}</style></head><body>"
        f"<h2>{escape(asunto)}</h2><div class='sub'>{escape(periodo)}</div>{''.join(bloques)}{err}"
        "<p class='sub'>Fuentes: API de datos abiertos del BOE y feeds de los boletines provinciales. "
        "Comprueba siempre plazos y bases en el boletín original.</p></body></html>"
    )
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", normalizar(tema)).strip("-") or "informe"
    ruta = Path(carpeta) / f"{slug}-{datetime.now():%Y%m%d-%H%M}.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta
