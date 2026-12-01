"""
Aviso de cambios en las leyes del temario.

Dos fuentes, que se complementan:

1. El BOE de cada día: disposiciones cuyo título modifica, deroga o refunde una
   ley del temario ("Real Decreto …, por el que se modifica el Real Decreto
   314/2006…"). Avisa el mismo día que se publica.
2. La legislación consolidada del BOE (API de datos abiertos): para cada ley,
   la lista de normas que la han modificado, con qué artículo cambia cada una.
   Se guarda la lista conocida en data/temario.json y se avisa de las nuevas.
   También avisa si una ley del temario está derogada.

Los avisos se juntan por norma, así que la misma modificación no sale dos veces.
"""
from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path

from . import boe
from .comun import Http, normalizar

API = "https://www.boe.es/datosabiertos/api/legislacion-consolidada/id/{}/{}"
CONSOLIDADA = "https://www.boe.es/buscar/act.php?id={}"
DISPOSICION = "https://www.boe.es/diario_boe/txt.php?id={}"

# Para que un título del BOE cuente como cambio, además de citar la ley tiene que
# modificarla, derogarla, refundirla o corregirla (si no, sale en cualquier convenio).
_RE_CAMBIO = re.compile(r"modific|deroga|texto refundido|correccion de errores|se aprueba el reglamento|desarroll")


@dataclass
class Cambio:
    ley: str          # nombre de la ley del temario
    descripcion: str  # "SE MODIFICA el art. 77, por Ley 15/2022"
    enlace: str       # la norma que la cambia
    vigente: str      # texto consolidado de la ley del temario
    origen: str       # "BOE del 01/12/2026" o "legislación consolidada"
    clave: str


def _lista(x) -> list:
    return x if isinstance(x, list) else ([x] if x else [])


def _posteriores(analisis) -> list[dict]:
    """Normas posteriores que afectan a la ley: [{id_norma, relacion, texto}]."""
    salida = []
    for bloque in _lista(analisis):
        refs = (bloque or {}).get("referencias", {}) or {}
        for grupo in _lista(refs.get("posteriores")):
            for p in _lista((grupo or {}).get("posterior")):
                if p and p.get("id_norma"):
                    salida.append({
                        "id_norma": p["id_norma"],
                        "relacion": (p.get("relacion") or {}).get("texto", ""),
                        "texto": " ".join((p.get("texto") or "").split()),
                    })
    return salida


def _orden(id_norma: str) -> tuple[int, int]:
    m = re.search(r"(\d{4})-(\d+)$", id_norma)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def _patrones(meta: dict) -> list[str]:
    """Cómo se cita la ley en un título del BOE: 'ley 39/2015', 'real decreto 314/2006'…"""
    rango = normalizar((meta.get("rango") or {}).get("texto", ""))
    numero = meta.get("numero_oficial", "")
    if numero:
        return [f"{rango} {numero}"]
    if "constitucion" in rango:
        return ["constitucion espanola", "reforma del articulo"]
    return []


def _consultar(ley: dict, http: Http) -> dict:
    meta = http.get(API.format(ley["id"], "metadatos"), accept="application/json").json()["data"][0]
    analisis = http.get(API.format(ley["id"], "analisis"), accept="application/json").json().get("data")
    return {"meta": meta, "posteriores": _posteriores(analisis)}


def revisar(temario: list[dict], estado: dict, dias: list[date], http: Http) -> tuple[list[Cambio], list[str]]:
    """Devuelve (cambios nuevos, errores) y actualiza 'estado' (data/temario.json)."""
    leyes = estado.setdefault("leyes", {})
    avisados = set(estado.get("avisados", []))
    cambios: list[Cambio] = []
    errores: list[str] = []

    def nuevo(c: Cambio) -> None:
        if c.clave not in avisados:
            avisados.add(c.clave)
            cambios.append(c)

    # 1) Legislación consolidada
    with ThreadPoolExecutor(max_workers=6) as pool:
        consultas = list(pool.map(lambda l: _intentar(_consultar, l, http), temario))
    for ley, datos in zip(temario, consultas):
        nombre = ley.get("nombre") or ley["id"]
        if isinstance(datos, Exception):
            errores.append(f"Temario, {nombre}: {datos}")
            continue
        meta, posteriores = datos["meta"], datos["posteriores"]
        previo = leyes.get(ley["id"])
        vigente = meta.get("url_html_consolidada") or CONSOLIDADA.format(ley["id"])
        derogada = meta.get("estatus_derogacion") == "S"
        if previo is not None:
            conocidas = set(previo.get("posteriores", []))
            for p in sorted(posteriores, key=lambda p: _orden(p["id_norma"])):
                if p["id_norma"] not in conocidas:
                    nuevo(Cambio(nombre, f"{p['relacion']} {p['texto']}".strip(), DISPOSICION.format(p["id_norma"]),
                                 vigente, "legislación consolidada", f"{ley['id']}|{p['id_norma']}"))
        if derogada and not (previo or {}).get("derogada"):
            # La referencia que la deroga (o deja sin efecto); si no hay, la más reciente
            derogan = [p for p in posteriores if re.search(r"DEROG|SIN EFECTO", p["relacion"])]
            ultima = max(derogan or posteriores, key=lambda p: _orden(p["id_norma"]), default=None)
            detalle = f" Última referencia: {ultima['relacion']} {ultima['texto']}" if ultima else ""
            nuevo(Cambio(nombre, "Esta norma está DEROGADA: comprueba qué norma la sustituye y estudia esa."
                         + detalle, DISPOSICION.format(ultima["id_norma"]) if ultima else vigente,
                         vigente, "legislación consolidada", f"{ley['id']}|derogada"))
        recientes = sorted(posteriores, key=lambda p: _orden(p["id_norma"]), reverse=True)[:3]
        leyes[ley["id"]] = {
            "nombre": nombre, "titulo": meta.get("titulo", ""), "derogada": derogada,
            "actualizada": meta.get("fecha_actualizacion", "")[:8], "vigente": vigente,
            "patrones": _patrones(meta), "posteriores": [p["id_norma"] for p in posteriores],
            "recientes": recientes,
        }

    # 2) BOE de los días revisados (secciones I y III)
    por_patron = [(lid, d["nombre"], d["vigente"], p) for lid, d in leyes.items()
                  if lid in {l["id"] for l in temario} for p in d.get("patrones", [])]
    for dia in dias:
        try:
            datos = boe.sumario(dia, http)
        except Exception as e:
            errores.append(f"Temario, BOE {dia:%d/%m/%Y}: {e}")
            continue
        if not datos:
            continue
        for _sec, _dep, it in boe.disposiciones(datos, ["1", "3"]):
            titulo = normalizar(it["titulo"])
            if not _RE_CAMBIO.search(titulo):
                continue
            for lid, nombre, vigente, patron in por_patron:
                if re.search(rf"(?<![\d/]){re.escape(patron)}(?![\d/])", titulo):
                    nuevo(Cambio(nombre, it["titulo"], it.get("url_html") or DISPOSICION.format(it["identificador"]),
                                 vigente, f"BOE del {dia:%d/%m/%Y}", f"{lid}|{it['identificador']}"))

    estado["avisados"] = sorted(avisados)
    estado["revisado"] = date.today().isoformat()
    return cambios, errores


def _intentar(funcion, *args):
    try:
        return funcion(*args)
    except Exception as e:  # una ley que falla no debe tumbar el resto
        return e


def cargar(ruta: str) -> dict:
    try:
        return json.loads(Path(ruta).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def guardar(ruta: str, estado: dict) -> None:
    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    Path(ruta).write_text(json.dumps(estado, ensure_ascii=False, indent=1), encoding="utf-8")


# ------------------------------------------------------------------ informe

CSS = """
.caja.tem{background:#f3e8fd;border-color:#d7b8f3} .caja.tem h4{color:#6a1b9a}
.ley{border:1px solid #e3e6ea;border-radius:6px;padding:8px 12px;margin:8px 0;background:#fcfcfd}
.ley.der{border-color:#f5c2c0;background:#fdf3f2} .ley-t{font-weight:600}
.ley small{color:#666} .ley ul{margin:4px 0 0;padding-left:18px;font-size:13px}
"""


def caja_html(cambios: list[Cambio]) -> str:
    if not cambios:
        return ""
    items = "".join(
        f"<li><b>{escape(c.ley)}</b>: {escape(c.descripcion[:300])} "
        f"<small>({escape(c.origen)})</small> · <a href='{escape(c.enlace)}'>ver la norma</a>"
        f" · <a href='{escape(c.vigente)}'>texto vigente</a></li>"
        for c in cambios
    )
    return (f"<div class='caja tem'><h4>Cambios en tu temario ({len(cambios)})</h4><ul>{items}</ul>"
            "<small>Revisa tus apuntes con el texto vigente. Estado de todas las leyes: temario.html</small></div>")


def pagina_html(estado: dict, temario: list[dict], carpeta: str, tema: str) -> Path:
    """informes/temario.html: estado de cada ley del temario."""
    bloques = []
    for ley in temario:
        d = estado.get("leyes", {}).get(ley["id"])
        if not d:
            bloques.append(f"<div class='ley'><div class='ley-t'>{escape(ley.get('nombre', ley['id']))}</div>"
                           "<small>No se pudo consultar.</small></div>")
            continue
        act = d.get("actualizada", "")
        act = f"{act[6:8]}/{act[4:6]}/{act[:4]}" if len(act) == 8 else "?"
        recientes = "".join(
            f"<li>{escape(p['relacion'])} {escape(p['texto'][:200])} "
            f"<a href='{DISPOSICION.format(p['id_norma'])}'>{escape(p['id_norma'])}</a></li>"
            for p in d.get("recientes", [])
        )
        aviso = " <b style='color:#c62828'>DEROGADA</b>" if d.get("derogada") else ""
        bloques.append(
            f"<div class='ley{' der' if d.get('derogada') else ''}'><div class='ley-t'>"
            f"<a href='{escape(d['vigente'])}'>{escape(d['nombre'])}</a>{aviso}</div>"
            f"<small>{escape(d.get('titulo', ''))} · versión consolidada del {act}</small>"
            f"{'<ul>' + recientes + '</ul>' if recientes else ''}</div>"
        )
    from .informe import CSS as CSS_INFORME

    html = (
        f"<html><head><meta charset='utf-8'><title>{escape(tema)}: estado del temario</title>"
        f"<style>{CSS_INFORME}{CSS}</style></head><body><h2>{escape(tema)}: estado del temario</h2>"
        f"<div class='sub'>Revisado el {date.today():%d/%m/%Y}. Cada ley enlaza a su texto vigente en el BOE y "
        f"muestra sus últimas modificaciones. Las leyes se configuran con TEMARIO en config.py.</div>"
        f"{''.join(bloques)}</body></html>"
    )
    Path(carpeta).mkdir(parents=True, exist_ok=True)
    ruta = Path(carpeta) / "temario.html"
    ruta.write_text(html, encoding="utf-8")
    return ruta
