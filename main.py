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

from buscador import analisis, boe, bop, informe, seguimiento, temario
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


def marcar_ocultos(resultados: list, sistemas: list[str]) -> None:
    """Marca como ocultos los resultados cuyo sistema de acceso está en la lista. Si el anuncio
    tiene varios grupos de plazas, solo se oculta si todos son de sistemas ocultos."""
    ocultar = set(sistemas)
    if not ocultar:
        return
    for r in resultados:
        if r.puestos:
            r.oculto = all(s in ocultar for _, _, s in r.puestos)
        else:
            r.oculto = r.sistema in ocultar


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


# Nombres que delatan un organismo de cada comunidad en los títulos del BOE
_PISTAS_COMUNIDAD = {
    "galicia": ["galicia", "xunta", "concello", "deputacion"],
    "pais vasco": ["pais vasco", "euskadi", "eusko", "foral de bizkaia", "foral de gipuzkoa", "foral de alava",
                   "foral de araba", "vizcaya", "guipuzcoa", "araba", "udala"],
    "cataluna": ["cataluna", "catalunya", "generalitat de catalunya", "ajuntament"],
}


def resultados_excluidos(resultados: list, comunidades: list[str]) -> set[str]:
    """Ids de los resultados del BOE cuyo título nombra una provincia o un organismo de las
    comunidades excluidas, p. ej. "Ayuntamiento de Narón (A Coruña)" o "Xunta de Galicia"."""
    if not comunidades:
        return set()
    alias = {_clave(k): v for k, v in ALIAS.items()}
    pistas: list[str] = []
    for nombre in comunidades:
        com = _clave(alias.get(_clave(nombre), nombre))
        for c, provincias in COMUNIDADES.items():
            if _clave(c) == com:
                # Provincias entre paréntesis, como las pone el BOE: "(A Coruña)", "(Bizkaia)"
                pistas += [f"({_clave(p)})" for p in provincias] + [f"de {_clave(p)}," for p in provincias]
                pistas += _PISTAS_COMUNIDAD.get(com, [])
    return {
        r.id for r in resultados
        if r.fuente == "BOE" and any(p in _clave(r.titulo) for p in pistas)
    }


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
    p.add_argument("--no-guardar", action="store_true",
                   help="no guardar nada en data/ (vistos, seguimiento, temario): para pruebas")
    p.add_argument("--sin-ocultar", action="store_true", help="no ocultar nada (ignora OCULTAR_SISTEMAS)")
    p.add_argument("--solo-boe", action="store_true")
    p.add_argument("--solo-bop", action="store_true")
    p.add_argument("--abrir", action="store_true", help="abrir el informe en el navegador al terminar")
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
        excluidas = provincias_elegidas(getattr(config, "EXCLUIR_COMUNIDADES", []), []) or set()
        fuentes = [
            f for f in FUENTES_BOP
            if f.get("activo", True)
            and (provincias is None or _clave(f["provincia"]) in provincias)
            and _clave(f["provincia"]) not in excluidas
        ]
        if provincias is not None:
            provincias -= excluidas
        if excluidas:
            log.info("Excluidas por EXCLUIR_COMUNIDADES: %s", ", ".join(getattr(config, "EXCLUIR_COMUNIDADES", [])))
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

    # Anuncios del BOE de organismos de las comunidades excluidas
    fuera = resultados_excluidos(resultados, getattr(config, "EXCLUIR_COMUNIDADES", []))
    if fuera:
        log.info("Descartados %d anuncio(s) del BOE de comunidades excluidas.", len(fuera))
        resultados = [r for r in resultados if r.id not in fuera]

    # Fase del proceso, plazas, plazo de solicitud y fecha de examen
    analizar_resultados(resultados, http)

    # Ocultar los sistemas de acceso que no interesan (promoción interna, etc.)
    if not a.sin_ocultar:
        marcar_ocultos(resultados, getattr(config, "OCULTAR_SISTEMAS", []))

    # Seguimiento de cada convocatoria entre ejecuciones
    seguimiento_html = ""
    if getattr(config, "SEGUIMIENTO", False):
        datos_seg = seguimiento.cargar(config.ARCHIVO_SEGUIMIENTO)
        tocadas = seguimiento.actualizar(datos_seg, resultados)
        seguimiento_html = seguimiento.seccion_html(datos_seg, tocadas, {r.id for r in resultados})
        if not a.no_guardar:
            seguimiento.guardar(config.ARCHIVO_SEGUIMIENTO, datos_seg)
            seguimiento.pagina_html(datos_seg, config.CARPETA_INFORMES, config.TEMA)
        log.info("Seguimiento: %d convocatoria(s) con novedades, %d en total.", len(tocadas), len(datos_seg))

    # Cambios en las leyes del temario
    cambios_temario = []
    if getattr(config, "AVISO_TEMARIO", False) and getattr(config, "TEMARIO", []):
        estado_t = temario.cargar(config.ARCHIVO_TEMARIO)
        primera_vez = not estado_t.get("leyes")
        dias = [desde + timedelta(days=i) for i in range((a.hasta - desde).days + 1)]
        cambios_temario, errs = temario.revisar(config.TEMARIO, estado_t, dias, http)
        errores += errs
        if not a.no_guardar:
            temario.guardar(config.ARCHIVO_TEMARIO, estado_t)
            temario.pagina_html(estado_t, config.TEMARIO, config.CARPETA_INFORMES, config.TEMA)
        log.info("Temario: %d ley(es) revisada(s), %d cambio(s) nuevo(s)%s.", len(config.TEMARIO),
                 len(cambios_temario), " (primera revisión: se guarda el estado de cada ley)" if primera_vez else "")

    ruta = informe.generar(resultados, errores, config.CARPETA_INFORMES, periodo, config.TEMA, seguimiento_html,
                           cambios_temario)
    print()
    for c in cambios_temario:
        print(f"[Cambio en el temario] {c.ley}: {c.descripcion[:200]} ({c.origen})\n    {c.enlace}")
    visibles = [r for r in resultados if not r.oculto]
    for r in sorted(visibles, key=lambda r: (analisis.FASES[r.fase].orden, r.fuente)):
        grupos = " + ".join(f"{n or '?'} {c} ({s or '?'})" for n, c, s in r.puestos)
        datos = " · ".join(x for x in (
            grupos or r.categoria, "" if grupos else (f"{r.plazas} plaza(s)" if r.plazas else ""),
            "" if grupos else r.sistema,
            f"solicitudes hasta {r.plazo_fin:%d/%m/%Y}" if r.plazo_fin else (f"plazo: {r.plazo}" if r.plazo else ""),
            f"examen {r.examen:%d/%m/%Y}" if r.examen else "",
        ) if x)
        print(f"[{analisis.FASES[r.fase].nombre}] [{r.fuente} {r.fecha}] {r.titulo[:160]}"
              + (f"\n    → {datos}" if datos else "") + f"\n    {r.url}")
    ocultos = len(resultados) - len(visibles)
    print(f"\n{len(visibles)} novedad(es)" + (f" (y {ocultos} ocultada(s) por su sistema de acceso)" if ocultos else "")
          + f". Informe: {ruta}")

    if not a.no_guardar:
        guardar_vistos(ruta_vistos, vistos | set(unicos))
    if a.abrir:
        import webbrowser

        webbrowser.open(Path(ruta).resolve().as_uri())
    return 0


if __name__ == "__main__":
    sys.exit(main())
