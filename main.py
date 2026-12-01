"""
Busca en el BOE y en los boletines provinciales las disposiciones que
coinciden con las palabras clave de config.py y genera un informe HTML.

Uso:
    python main.py                 # usa DIAS de config.py
    python main.py --dias 7        # últimos 7 días
    python main.py --todo          # ignora lo ya avisado (data/vistos.json)
    python main.py --solo-boe      # sin boletines provinciales
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from datetime import date, timedelta
from pathlib import Path

import config
from concurrent.futures import ThreadPoolExecutor

from buscador import analisis, boe, bop, informe
from buscador.comun import Filtro, Http, limpiar_html, log, normalizar
from fuentes_bop import ALIAS, COMUNIDADES, FUENTES_BOP


def _clave(nombre: str) -> str:
    """Nombre comparable: sin tildes, minúsculas y con guiones como espacios."""
    return " ".join(normalizar(nombre).replace("-", " ").split())


def provincias_elegidas(comunidades: list[str], provincias: list[str]) -> set[str] | None:
    """Une las provincias de las comunidades elegidas y las provincias sueltas.
    Devuelve None si no se ha elegido nada (= leer todas)."""
    if not comunidades and not provincias:
        return None
    alias = {_clave(k): v for k, v in ALIAS.items()}
    por_comunidad = {_clave(c): ps for c, ps in COMUNIDADES.items()}
    conocidas = {_clave(p) for ps in COMUNIDADES.values() for p in ps}
    elegidas: set[str] = set()
    for nombre in comunidades:
        clave = _clave(alias.get(_clave(nombre), nombre))
        if clave in por_comunidad:
            elegidas |= {_clave(p) for p in por_comunidad[clave]}
        else:
            log.warning("Comunidad desconocida en config.py: %r. Válidas: %s", nombre, ", ".join(COMUNIDADES))
    for nombre in provincias:
        clave = _clave(alias.get(_clave(nombre), nombre))
        if clave in conocidas:
            elegidas.add(clave)
        else:
            log.warning("Provincia desconocida en config.py: %r", nombre)
    return elegidas


_FASES_CON_TEXTO = {"plazo", "bases", "oep", "admitidos", "examen"}


def analizar_resultados(resultados: list, http: Http) -> None:
    """Clasifica cada resultado. En las fases que importan (plazo, bases, examen…) abre
    el texto del anuncio una vez para sacar el plazo de solicitud y la fecha de examen."""

    def uno(r):
        texto = ""
        boletin_entero = r.motivo == "sumario" or "boletín completo" in r.titulo
        if not boletin_entero and r.url and analisis.fase(r.titulo, r.fuente).clave in _FASES_CON_TEXTO:
            try:
                if r.fuente == "BOE" and "txt.php" in r.url:
                    # La versión XML trae solo el texto del anuncio, sin el menú de la web
                    xml = http.get(r.url.replace("txt.php", "xml.php")).content.decode("utf-8", "replace")
                    cuerpo = re.search(r"(?is)<texto>(.*?)</texto>", xml)
                    texto = limpiar_html(cuerpo.group(1)) if cuerpo else ""
                else:
                    texto = http.texto(r.url, max_paginas=15)
            except Exception as e:  # sin texto se analiza solo con título y extracto
                log.debug("Sin texto para analizar %s: %s", r.url, e)
        analisis.analizar(r, texto)

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(uno, resultados))


def cargar_vistos(ruta: Path) -> set[str]:
    try:
        return set(json.loads(ruta.read_text(encoding="utf-8")))
    except (FileNotFoundError, ValueError):
        return set()


def guardar_vistos(ruta: Path, vistos: set[str]) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(sorted(vistos), ensure_ascii=False, indent=0), encoding="utf-8")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dias", type=int, default=config.DIAS, help="días hacia atrás (por defecto config.DIAS)")
    p.add_argument("--hasta", type=date.fromisoformat, default=date.today(), help="último día, AAAA-MM-DD")
    p.add_argument("--todo", action="store_true", help="no filtrar lo ya avisado")
    p.add_argument("--no-guardar", action="store_true", help="no actualizar data/vistos.json")
    p.add_argument("--solo-boe", action="store_true")
    p.add_argument("--solo-bop", action="store_true")
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args()

    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO, format="%(message)s")
    logging.getLogger("urllib3").setLevel(logging.WARNING)

    desde = a.hasta - timedelta(days=max(a.dias, 1) - 1)
    periodo = f"Del {desde:%d/%m/%Y} al {a.hasta:%d/%m/%Y}"
    log.info("%s", periodo)

    ruta_vistos = Path(config.ARCHIVO_VISTOS)
    vistos = set() if a.todo else cargar_vistos(ruta_vistos)
    filtro = Filtro(config.PALABRAS_TITULO, config.PALABRAS_TEXTO, config.EXCLUIR)
    http = Http(timeout=config.TIMEOUT, pausa=config.PAUSA_ENTRE_DESCARGAS)

    resultados, errores = [], []

    if config.LEER_BOE and not a.solo_bop:
        dia = desde
        while dia <= a.hasta:
            try:
                res, _ = boe.buscar(
                    dia, filtro, http, config.SECCIONES_BOE, config.BOE_DEPARTAMENTOS_TEXTO_COMPLETO, vistos
                )
                resultados += res
            except Exception as e:
                errores.append(f"BOE {dia:%d/%m/%Y}: {e}")
                log.warning("BOE %s: %s", f"{dia:%d/%m/%Y}", e)
            dia += timedelta(days=1)

    if config.LEER_BOP and not a.solo_boe:
        provincias = provincias_elegidas(getattr(config, "COMUNIDADES", []), config.PROVINCIAS)
        fuentes = [
            f for f in FUENTES_BOP
            if f.get("activo", True) and (provincias is None or _clave(f["provincia"]) in provincias)
        ]
        if provincias is not None:
            sin_fuente = sorted(p for p in provincias if p not in {_clave(f["provincia"]) for f in fuentes})
            if sin_fuente:
                nombres = {_clave(p): p for ps in COMUNIDADES.values() for p in ps}
                log.info("Sin boletín que se pueda leer: %s (ver NO_LEIDOS y EXCLUIDOS_CATALAN en fuentes_bop.py)",
                         ", ".join(nombres.get(p, p) for p in sin_fuente))
        log.info("Leyendo %d boletines provinciales/autonómicos…", len(fuentes))
        res, errs = bop.buscar(fuentes, desde, a.hasta, filtro, http, config.BOP_LEER_TEXTO, vistos)
        resultados += res
        errores += errs

    # Quitar duplicados dentro de la misma ejecución
    unicos = {r.id: r for r in resultados}
    resultados = list(unicos.values())

    # Fase del proceso, plazas, plazo de solicitud y fecha de examen
    analizar_resultados(resultados, http)

    ruta = informe.generar(resultados, errores, config.CARPETA_INFORMES, periodo, config.TEMA)
    print()
    for r in sorted(resultados, key=lambda r: (analisis.FASES[r.fase].orden, r.fuente)):
        grupos = " + ".join(f"{n or '?'} {c} ({s or '?'})" for n, c, s in r.puestos)
        datos = " · ".join(x for x in (
            grupos or r.categoria, "" if grupos else (f"{r.plazas} plaza(s)" if r.plazas else ""),
            "" if grupos else r.sistema,
            f"solicitudes hasta {r.plazo_fin:%d/%m/%Y}" if r.plazo_fin else (f"plazo: {r.plazo}" if r.plazo else ""),
            f"examen {r.examen:%d/%m/%Y}" if r.examen else "",
        ) if x)
        print(f"[{analisis.FASES[r.fase].nombre}] [{r.fuente} {r.fecha}] {r.titulo[:160]}"
              + (f"\n    → {datos}" if datos else "") + f"\n    {r.url}")
    print(f"\n{len(resultados)} novedad(es). Informe: {ruta}")

    if not a.no_guardar:
        guardar_vistos(ruta_vistos, vistos | set(unicos))
    return 0


if __name__ == "__main__":
    sys.exit(main())
