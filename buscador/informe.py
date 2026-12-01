"""Generación del informe HTML, agrupado por fase del proceso selectivo."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime
from html import escape
from pathlib import Path

from .analisis import FASES
from .comun import Resultado, normalizar
from .seguimiento import CSS as CSS_SEGUIMIENTO
from .temario import CSS as CSS_TEMARIO
from .temario import caja_html as caja_temario

CSS = """
body{font-family:Segoe UI,Arial,sans-serif;color:#222;max-width:960px;margin:16px auto;padding:0 12px}
h2{color:#b3261e;margin-bottom:4px} .sub{color:#666;font-size:13px}
h3{margin:28px 0 6px;padding:4px 0 4px 10px;border-left:6px solid var(--c);font-size:17px}
h3 small{color:#888;font-weight:normal}
table{border-collapse:collapse;width:100%}
td{border-bottom:1px solid #e5e5e5;padding:10px 6px;vertical-align:top;font-size:14px}
.f{white-space:nowrap;color:#666;width:84px;font-size:13px}
.org{font-size:12px;color:#666;margin-bottom:3px}
.ext{font-size:13px;color:#444;background:#f6f6f6;padding:6px;margin-top:6px;border-radius:4px}
.lnk{font-size:12px;margin-top:4px;color:#888} a{color:#0b57d0}
.tags{margin-top:5px} .tag{display:inline-block;font-size:12px;padding:1px 7px;border-radius:10px;
  background:#eef1f5;color:#333;margin:2px 4px 0 0;border:1px solid #dde3ea}
.tag.fin{background:#fdecea;border-color:#f5c2c0;color:#a11}
.tag.exa{background:#fff6dc;border-color:#f3dd9a;color:#7a5600}
.tag.pi{background:#f1f1f1;color:#777}
.caja{background:#fdecea;border:1px solid #f5c2c0;border-radius:6px;padding:10px 14px;margin:16px 0}
.caja h4{margin:0 0 6px;color:#a11} .caja li{margin:3px 0;font-size:14px}
.caja.exa{background:#fff8e6;border-color:#f3dd9a} .caja.exa h4{color:#7a5600}
.err{font-size:12px;color:#8a5a00;background:#fff8e1;padding:8px;border-radius:4px;margin-top:24px}
.ocultos{margin-top:28px;color:#555} .ocultos summary{cursor:pointer;font-size:14px;padding:6px 0}
"""


def _fecha(d) -> str:
    return f"{d:%d/%m/%Y}" if d else ""


def _quedan(d: date) -> str:
    dias = (d - date.today()).days
    return "termina hoy" if dias == 0 else ("terminado" if dias < 0 else f"quedan {dias} días")


def _etiquetas(r: Resultado) -> str:
    tags = []
    if r.puestos:  # varios grupos de plazas en el mismo anuncio
        for n, cat, sist in r.puestos:
            clase = "tag" if sist in ("Acceso libre", "") else "tag pi"
            texto = f"{n} × {cat}" if n else cat
            tags.append(f"<span class='{clase}'>{escape(texto)}{' · ' + escape(sist) if sist else ''}</span>")
    else:
        if r.categoria:
            tags.append(f"<span class='tag'>{escape(r.categoria)}</span>")
        if r.plazas:
            tags.append(f"<span class='tag'>{r.plazas} plaza{'s' if r.plazas > 1 else ''}</span>")
        if r.sistema:
            clase = "tag pi" if r.sistema != "Acceso libre" else "tag"
            tags.append(f"<span class='{clase}'>{escape(r.sistema)}</span>")
    if r.plazo_fin:
        tags.append(f"<span class='tag fin'>Solicitudes hasta el {_fecha(r.plazo_fin)} (aprox.) · {_quedan(r.plazo_fin)}</span>")
    elif r.plazo:
        tags.append(f"<span class='tag fin'>Plazo: {escape(r.plazo)}</span>")
    if r.examen:
        tags.append(f"<span class='tag exa'>Examen: {_fecha(r.examen)}</span>")
    return f"<div class='tags'>{''.join(tags)}</div>" if tags else ""


def _fila(r: Resultado) -> str:
    ext = f"<div class='ext'>{escape(r.extracto)}</div>" if r.extracto else ""
    pdf = f"<a href='{escape(r.url_pdf)}'>PDF</a> · " if r.url_pdf else ""
    org = " · ".join(x for x in (r.fuente, r.seccion, r.organismo) if x)
    return (
        f"<tr><td class='f'>{escape(r.fecha)}</td><td><div class='org'>{escape(org)}</div>"
        f"<a href='{escape(r.url)}'>{escape(r.titulo)}</a>{_etiquetas(r)}{ext}"
        f"<div class='lnk'>{pdf}encontrado por {escape(r.motivo)}</div></td></tr>"
    )


def _resumen(r: Resultado) -> str:
    partes = [p for p in (r.categoria, f"{r.plazas} plazas" if r.plazas and r.plazas > 1 else
                          ("1 plaza" if r.plazas == 1 else "")) if p]
    detalle = f" — {', '.join(partes)}" if partes else ""
    titulo = r.titulo if len(r.titulo) < 140 else r.titulo[:137] + "…"
    return f"<a href='{escape(r.url)}'>{escape(titulo)}</a>{escape(detalle)} <small>({escape(r.fuente)})</small>"


def generar(
    resultados: list[Resultado], errores: list[str], carpeta: str, periodo: str, tema: str,
    seguimiento_html: str = "",
    cambios_temario: list | None = None,
) -> Path:
    """Escribe el informe HTML y devuelve su ruta. Los resultados marcados como ocultos
    (sistema de acceso en OCULTAR_SISTEMAS) van plegados al final."""
    hoy = date.today()
    ocultos = [r for r in resultados if r.oculto]
    resultados = [r for r in resultados if not r.oculto]
    asunto = f"{tema} en boletines oficiales: {len(resultados)} novedad(es)"

    # Cajas de arriba: cambios en el temario, plazos abiertos y próximos exámenes
    cajas = [caja_temario(cambios_temario)] if cambios_temario else []
    abiertos = sorted((r for r in resultados if r.plazo_fin and r.plazo_fin >= hoy), key=lambda r: r.plazo_fin)
    if abiertos:
        items = "".join(f"<li><b>{_fecha(r.plazo_fin)}</b> ({_quedan(r.plazo_fin)}) · {_resumen(r)}</li>" for r in abiertos)
        cajas.append(f"<div class='caja'><h4>Plazos de solicitud abiertos</h4><ul>{items}</ul></div>")
    examenes = sorted((r for r in resultados if r.examen and r.examen >= hoy), key=lambda r: r.examen)
    if examenes:
        items = "".join(f"<li><b>{_fecha(r.examen)}</b> · {_resumen(r)}</li>" for r in examenes)
        cajas.append(f"<div class='caja exa'><h4>Próximos exámenes</h4><ul>{items}</ul></div>")

    # Bloques por fase
    grupos: dict[str, list[Resultado]] = defaultdict(list)
    for r in resultados:
        grupos[r.fase].append(r)
    bloques = []
    for clave in sorted(grupos, key=lambda k: FASES[k].orden):
        fase = FASES[clave]
        filas = "\n".join(_fila(r) for r in sorted(
            grupos[clave], key=lambda r: (r.fecha[6:] + r.fecha[3:5] + r.fecha[:2]) if r.fecha else "", reverse=True))
        bloques.append(f"<h3 style='--c:{fase.color}'>{escape(fase.nombre)} <small>({len(grupos[clave])})</small></h3>"
                       f"<table>{filas}</table>")
    if not bloques:
        bloques.append(f"<p>Nada nuevo sobre {escape(tema.lower())} en este periodo.</p>")
    if seguimiento_html:
        bloques.insert(0, seguimiento_html)
    if ocultos:
        filas = "\n".join(_fila(r) for r in ocultos)
        sistemas = sorted({r.sistema for r in ocultos if r.sistema})
        bloques.append(
            f"<details class='ocultos'><summary>Ocultados {len(ocultos)} resultado(s) por su sistema de acceso "
            f"({escape(', '.join(sistemas))}). Se configura con OCULTAR_SISTEMAS en config.py.</summary>"
            f"<table>{filas}</table></details>"
        )
    err = ""
    if errores:
        err = "<div class='err'><b>Boletines que no se pudieron leer:</b><br>" + "<br>".join(map(escape, errores)) + "</div>"

    html = (
        f"<html><head><meta charset='utf-8'><title>{escape(asunto)}</title><style>{CSS}{CSS_SEGUIMIENTO}{CSS_TEMARIO}</style></head><body>"
        f"<h2>{escape(asunto)}</h2><div class='sub'>{escape(periodo)}</div>{''.join(cajas)}{''.join(bloques)}{err}"
        "<p class='sub'>Fuentes: API de datos abiertos del BOE y boletines provinciales. La fase, las plazas y "
        "los plazos se deducen automáticamente del texto: los plazos no descuentan festivos autonómicos ni "
        "locales. Comprueba siempre plazos y bases en el boletín original.</p></body></html>"
    )
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", normalizar(tema)).strip("-") or "informe"
    ruta = Path(carpeta) / f"{slug}-{datetime.now():%Y%m%d-%H%M}.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta
