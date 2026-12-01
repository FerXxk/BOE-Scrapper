"""
Seguimiento de convocatorias entre ejecuciones.

Cada convocatoria es un organismo + una categoría (p. ej. "Ayuntamiento de
Toledo · Bombero/a-conductor/a"). Sus anuncios (bases, extracto en el BOE,
admitidos, examen…) se van añadiendo a una línea de tiempo que se guarda en
data/convocatorias.json, así que el informe puede enseñar en qué punto está
cada proceso aunque los anuncios salieran en días distintos.
"""
from __future__ import annotations

import json
from datetime import date, datetime
from html import escape
from pathlib import Path

from .analisis import CATEGORIAS_SEGUIMIENTO, FASES

# "Bombero/a" y "Bombero/a-conductor/a" suelen ser el mismo proceso dicho de dos formas
_FAMILIA = {"Bombero/a": "bombero", "Bombero/a-conductor/a": "bombero"}

# Fases que hacen avanzar el proceso (las correcciones y recursos no cambian el estado)
_FASES_ESTADO = ["oep", "bases", "plazo", "admitidos", "examen", "resultados", "nombramiento"]

_SIGUIENTE = {
    "oep": "Bases de la convocatoria",
    "bases": "Extracto en el BOE, que abre el plazo de solicitudes",
    "plazo": "Lista provisional de admitidos y excluidos",
    "admitidos": "Lista definitiva de admitidos / fecha del examen",
    "admitidos_def": "Tribunal y fecha del primer ejercicio",
    "examen": "Resultados de las pruebas",
    "resultados": "Propuesta de nombramiento",
    "nombramiento": "Proceso terminado",
}


def _iso(d) -> str | None:
    return d.isoformat() if isinstance(d, date) else None


def _fecha_iso(ddmmaaaa: str) -> str:
    if not ddmmaaaa:
        return ""
    d, m, a = ddmmaaaa.split("/")
    return f"{a}-{m}-{d}"


def cargar(ruta: str) -> dict:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def guardar(ruta: str, datos: dict) -> None:
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")


def actualizar(datos: dict, resultados: list) -> list[str]:
    """Añade los resultados a sus convocatorias. Devuelve las claves tocadas en esta ejecución."""
    tocadas = []
    hoy = date.today().isoformat()
    for r in resultados:
        # Solo se siguen procesos selectivos de bomberos con organismo reconocible; no los
        # boletines enteros ni las páginas de sumario (no se sabe qué organismo es)
        boletin_entero = r.motivo == "sumario" or "boletín completo" in r.titulo
        if (r.oculto or boletin_entero or not r.org_clave or r.fase == "otros"
                or r.categoria not in CATEGORIAS_SEGUIMIENTO):
            continue
        clave = f"{r.org_clave}|{_FAMILIA.get(r.categoria, r.categoria)}"
        c = datos.setdefault(clave, {
            "organismo": r.org_nombre, "categoria": r.categoria, "plazas": None, "sistema": "",
            "eventos": [], "plazo_fin": None, "examen": None, "creado": hoy,
        })
        if r.categoria == "Bombero/a-conductor/a":  # el nombre más concreto que se haya visto
            c["categoria"] = r.categoria
        if any(e["id"] == r.id for e in c["eventos"]):
            continue
        c["eventos"].append({
            "id": r.id, "fecha": _fecha_iso(r.fecha) or hoy, "fase": r.fase, "fuente": r.fuente,
            "titulo": r.titulo[:300], "url": r.url, "visto": hoy,
        })
        c["eventos"].sort(key=lambda e: e["fecha"])
        c["plazas"] = r.plazas or c["plazas"]
        c["sistema"] = r.sistema or c["sistema"]
        c["plazo_fin"] = _iso(r.plazo_fin) or c["plazo_fin"]
        c["examen"] = _iso(r.examen) or c["examen"]
        c["actualizado"] = hoy
        if clave not in tocadas:
            tocadas.append(clave)
    return tocadas


def estado(c: dict) -> tuple[str, str]:
    """(fase actual, siguiente paso esperado)."""
    avance = [e for e in c["eventos"] if e["fase"] in _FASES_ESTADO]
    if not avance:
        return "", ""
    ultimo = max(avance, key=lambda e: (_FASES_ESTADO.index(e["fase"]), e["fecha"]))
    fase = ultimo["fase"]
    if fase == "admitidos" and "definitiv" in ultimo["titulo"].lower():
        return fase, _SIGUIENTE["admitidos_def"]
    return fase, _SIGUIENTE[fase]


def _bloque(clave: str, c: dict, nuevos: set[str]) -> str:
    fase, siguiente = estado(c)
    datos = " · ".join(x for x in (
        f"{c['plazas']} plaza{'s' if (c['plazas'] or 0) > 1 else ''}" if c.get("plazas") else "",
        c.get("sistema", ""),
    ) if x)
    marcas = []
    hoy = date.today().isoformat()
    if c.get("plazo_fin"):
        fin = date.fromisoformat(c["plazo_fin"])
        abierto = c["plazo_fin"] >= hoy
        marcas.append(f"<span class='tag fin'>Solicitudes hasta el {fin:%d/%m/%Y}"
                      f"{' (aprox.)' if abierto else ' · cerrado'}</span>")
    if c.get("examen"):
        ex = date.fromisoformat(c["examen"])
        marcas.append(f"<span class='tag exa'>Examen: {ex:%d/%m/%Y}</span>")
    filas = []
    for e in c["eventos"]:
        f = FASES.get(e["fase"], FASES["otros"])
        nuevo = " <b class='nuevo'>nuevo</b>" if e["id"] in nuevos else ""
        fecha = datetime.fromisoformat(e["fecha"]).strftime("%d/%m/%Y") if e["fecha"] else ""
        filas.append(
            f"<li><span class='pt' style='background:{f.color}'></span><span class='tl-f'>{fecha}</span> "
            f"<b>{escape(f.nombre)}</b> · <a href='{escape(e['url'])}'>{escape(e['titulo'][:160])}</a> "
            f"<small>({escape(e['fuente'])})</small>{nuevo}</li>"
        )
    actual = f"<span class='tag'>Ahora: {escape(FASES[fase].nombre)}</span>" if fase else ""
    sig = f"<div class='sig'>Siguiente paso esperado: <b>{escape(siguiente)}</b></div>" if siguiente else ""
    return (
        f"<div class='conv'><div class='conv-t'>{escape(c['organismo'])} — {escape(c['categoria'])}"
        f"{' <small>(' + escape(datos) + ')</small>' if datos else ''}</div>"
        f"<div class='tags'>{actual}{''.join(marcas)}</div><ul class='tl'>{''.join(filas)}</ul>{sig}</div>"
    )


CSS = """
.conv{border:1px solid #e3e6ea;border-radius:6px;padding:10px 14px;margin:10px 0;background:#fcfcfd}
.conv-t{font-weight:600;font-size:15px} .conv-t small{font-weight:normal;color:#666}
.tl{list-style:none;padding-left:4px;margin:8px 0 4px;border-left:2px solid #e0e0e0}
.tl li{position:relative;padding:3px 0 3px 14px;font-size:13px}
.tl .pt{position:absolute;left:-7px;top:8px;width:10px;height:10px;border-radius:50%}
.tl-f{color:#666;display:inline-block;width:78px} .nuevo{color:#c62828;font-size:11px;margin-left:4px}
.sig{font-size:13px;color:#444;margin-top:4px}
"""


def seccion_html(datos: dict, tocadas: list[str], nuevos: set[str]) -> str:
    """Bloque del informe diario: las convocatorias con novedades en esta ejecución."""
    if not tocadas:
        return ""
    bloques = "".join(_bloque(k, datos[k], nuevos) for k in tocadas)
    return (f"<h3 style='--c:#1565c0'>Seguimiento de convocatorias <small>({len(tocadas)} con novedades · "
            f"{len(datos)} en seguimiento, ver convocatorias.html)</small></h3>{bloques}")


def pagina_html(datos: dict, carpeta: str, tema: str) -> Path:
    """informes/convocatorias.html: todas las convocatorias en seguimiento, la más reciente arriba."""
    orden = sorted(datos, key=lambda k: datos[k].get("actualizado", ""), reverse=True)
    activas = [k for k in orden if estado(datos[k])[0] != "nombramiento"]
    terminadas = [k for k in orden if k not in activas]
    cuerpo = "".join(_bloque(k, datos[k], set()) for k in activas) or "<p>Todavía no hay convocatorias en seguimiento.</p>"
    if terminadas:
        cuerpo += "<h3 style='--c:#455a64'>Terminadas</h3>" + "".join(_bloque(k, datos[k], set()) for k in terminadas)
    from .informe import CSS as CSS_INFORME  # mismo estilo que el informe diario

    html = (
        f"<html><head><meta charset='utf-8'><title>{escape(tema)}: convocatorias en seguimiento</title>"
        f"<style>{CSS_INFORME}{CSS}</style></head><body>"
        f"<h2>{escape(tema)}: convocatorias en seguimiento ({len(datos)})</h2>"
        f"<div class='sub'>Actualizado el {date.today():%d/%m/%Y}. Cada convocatoria agrupa los anuncios del mismo "
        f"organismo y categoría que ha ido encontrando el buscador.</div>{cuerpo}"
        "<p class='sub'>La agrupación y las fases se deducen automáticamente: comprueba siempre los boletines originales.</p>"
        "</body></html>"
    )
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    ruta = Path(carpeta) / "convocatorias.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta
