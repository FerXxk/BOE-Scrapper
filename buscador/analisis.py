"""
Análisis de cada resultado para quien prepara oposiciones:

  - fase del proceso (oferta de empleo, bases, plazo abierto, admitidos, examen…)
  - categoría, nº de plazas y sistema de acceso (libre, promoción interna…)
  - plazo de solicitud y, si se puede, la fecha límite
  - fecha de examen, si aparece en el texto

Todo con reglas sobre el texto (sin IA). Los resultados son una ayuda: el
boletín original manda.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, timedelta

from .comun import normalizar

# --------------------------------------------------------------------- fases

@dataclass(frozen=True)
class Fase:
    clave: str
    nombre: str
    orden: int        # orden en el informe
    color: str


FASES = {f.clave: f for f in [
    Fase("plazo", "Plazo de solicitud abierto", 1, "#c62828"),
    Fase("bases", "Bases / convocatoria", 2, "#2e7d32"),
    Fase("oep", "Oferta de empleo público", 3, "#558b2f"),
    Fase("admitidos", "Admitidos y excluidos", 4, "#ef6c00"),
    Fase("examen", "Tribunal / fecha de examen", 5, "#f9a825"),
    Fase("resultados", "Resultados y aprobados", 6, "#6a1b9a"),
    Fase("nombramiento", "Nombramientos", 7, "#455a64"),
    Fase("correccion", "Correcciones de errores", 8, "#78909c"),
    Fase("recurso", "Recursos judiciales", 9, "#78909c"),
    Fase("otros", "Normativa y otros", 10, "#90a4ae"),
]}

# El orden importa: se queda con la primera regla que encaja.
_REGLAS_FASE = [
    ("correccion", r"correccion (de )?(errore?s?|error material)|rectificacion|se corrige|corrige(n)? (el |los )?error"),
    ("recurso", r"recurso contencioso|emplazamiento|procedimiento abreviado|interposicion de recurso|recurso de alzada"),
    ("oep", r"oferta (de empleo publico|publica de empleo)"),
    ("admitidos", r"admitid|excluid"),
    ("examen", r"tribunal calificador|composicion del tribunal|fecha (de|del) (comienzo|primer|celebracion|realizacion)"
               r"|primer ejercicio|lugar,? (fecha|dia) y hora|calendario de (las )?pruebas|llamamiento"),
    ("resultados", r"aprobad[oa]s|calificacion(es)?|puntuacion|han superado|superado el proceso|propuesta de nombramiento"
                   r"|relacion (definitiva|provisional) de (personas )?aprobad|resultado"),
    ("nombramiento", r"nombramiento|toma de posesion|se nombra"),
    ("bases", r"\bbases\b|convocatoria|proceso selectivo|bolsa de (empleo|trabajo)|provision de"),
]

# Extractos del BOE de convocatorias locales y autonómicas: son los que abren el plazo.
_RE_EXTRACTO_BOE = re.compile(r"referente a la convocatoria|por la que se convoca|se convoca(n)? proceso")


def fase(titulo: str, fuente: str, texto: str = "") -> Fase:
    t = normalizar(titulo)
    if fuente == "BOE" and _RE_EXTRACTO_BOE.search(t) and not re.search(_REGLAS_FASE[0][1], t):
        return FASES["plazo"]
    for clave, patron in _REGLAS_FASE:
        if re.search(patron, t):
            return FASES[clave]
    # Si el título no dice nada, se mira el principio del texto, pero solo con las
    # reglas más claras (palabras como "resultado" o "nombramiento" salen en cualquier texto)
    if texto:
        n = normalizar(texto[:800])
        for clave, patron in _REGLAS_FASE:
            if clave in ("oep", "admitidos", "examen", "bases") and re.search(patron, n):
                return FASES[clave]
    return FASES["otros"]


# ------------------------------------------------------ plazas y categoría

_NUMEROS = {
    "una": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
    "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15,
    "dieciseis": 16, "diecisiete": 17, "dieciocho": 18, "diecinueve": 19, "veinte": 20,
    "veintiuna": 21, "veintiuno": 21, "veintidos": 22, "veinticinco": 25, "treinta": 30, "cuarenta": 40,
    "cincuenta": 50, "cien": 100,
}
_NUM = r"(\d{1,3}|" + "|".join(sorted(_NUMEROS, key=len, reverse=True)) + r")"
_RE_PLAZAS = re.compile(r"(?<![a-z0-9])" + _NUM + r"\s+(?:\(\d+\)\s+)?(plazas?|puestos?|prazas?)\b(?:\s+(?:vacantes?\s+)?de\s+)?([^.;:]{0,120})")
_RE_TEMA = re.compile(r"bomber|incendios|salvamento|speis|spei|sepei|emergencia|proteccion civil|forestal|bombeir")

# Más específicas primero
_CATEGORIAS = [
    ("Suboficial", r"suboficial"),
    ("Sargento", r"sargento|sarxento"),
    ("Cabo", r"\bcabo"),
    ("Subinspector", r"subinspector"),
    ("Inspector", r"\binspector"),
    ("Oficial", r"\boficial (tecnico|de bomberos|del servicio)|oficial/a tecnic"),
    ("Jefe de parque/servicio", r"jefe/?a? de (parque|servicio|zona|grupo)|xefe de parque"),
    ("Bombero/a forestal", r"bomber[oa]s?/?a? forestal|bombeir[oa]s? forestal"),
    ("Bombero/a-conductor/a", r"bomber[oa]s?/?a?[- ]+conductor|conductor/?a?[- ]+bomber"
                              r"|bombeir[oa]s?/?a?[- ]+condutor|condutor/?a?[- /]+bombeir"),
    ("Bombero/a", r"bomber[oa]|bombeir[oa]|suhiltzaile"),
    ("Conductor/a", r"conductor"),
    ("Operador/a de emergencias", r"operador/?a? de (emergencias|sala|central)|teleoperador"),
    ("Protección civil", r"proteccion civil"),
]


_CATEGORIAS_PROPIAS = {"Bombero/a forestal", "Bombero/a-conductor/a", "Bombero/a",
                       "Operador/a de emergencias", "Protección civil"}


def _numero(s: str) -> int | None:
    return int(s) if s.isdigit() else _NUMEROS.get(s)


def plazas_y_categoria(texto: str) -> tuple[int | None, str, int]:
    """Devuelve (nº de plazas, categoría, posición del fragmento elegido).
    Si la plaza no es de una categoría conocida, la categoría es el nombre literal
    de la plaza (p. ej. "Técnico/a especialista en SIG"), para ver que no es de bombero."""
    original = unicodedata.normalize("NFC", texto)
    n = normalizar(original)  # misma longitud que el original en NFC
    candidatos = list(_RE_PLAZAS.finditer(n))
    # Mejor el fragmento que habla de bomberos/incendios; si no, el que nombra una categoría conocida
    elegido = (next((m for m in candidatos if _RE_TEMA.search(m.group(3))), None)
               or next((m for m in candidatos if any(re.search(p, m.group(3)) for _, p in _CATEGORIAS)), None)
               or next((m for m in candidatos if len(m.group(3).strip()) > 3), None)
               or (candidatos[0] if candidatos else None))
    zona = elegido.group(3) if elegido else n[:600]
    categoria = next((nombre for nombre, p in _CATEGORIAS if re.search(p, zona)), "")
    if not categoria and elegido is None:
        categoria = next((nombre for nombre, p in _CATEGORIAS if re.search(p, n[:600])), "")
    if not categoria and elegido is not None:
        literal = original[elegido.start(3) : elegido.end(3)]
        literal = re.split(r",| pertenecientes? | por el sistema| mediante | en turno| del (excmo|ayuntamiento)", literal)[0]
        literal = literal.strip(" -–«»\"'")
        if 3 < len(literal) <= 90:
            categoria = literal[0].upper() + literal[1:]
    plazas = _numero(elegido.group(1)) if elegido else None
    return plazas, categoria, (elegido.start() if elegido else 0)


_SISTEMAS = [
    ("Promoción interna", r"promocion interna|concurso.oposicion\s+restringid|turno\s+restringido"),
    ("Libre designación", r"libre designacion"),
    ("Traslado / movilidad", r"concurso de traslados|concurso de meritos|movilidad|comision de servicios"),
    ("Interinidad / bolsa", r"interin|bolsa de (empleo|trabajo)|nombramiento provisional"),
    ("Acceso libre", r"turno libre|acceso libre|oposicion libre|turno de acceso libre|sistema general de acceso libre"),
]


def puestos(texto: str) -> list[tuple[int | None, str, str]]:
    """Todos los grupos de plazas de bombero/emergencias del anuncio, cada uno con su sistema.
    P. ej. La Oliva: [(5, "Bombero/a-conductor/a", "Acceso libre"), (5, "Cabo", "Promoción interna"), …]"""
    n = normalizar(texto)
    candidatos = list(_RE_PLAZAS.finditer(n))
    lista = []
    for i, m in enumerate(candidatos):
        categoria = next((nombre for nombre, p in _CATEGORIAS if re.search(p, m.group(3))), "")
        if not categoria:
            continue
        fin = candidatos[i + 1].start() if i + 1 < len(candidatos) else m.end() + 400
        tramo = n[m.start() : min(fin, m.start() + 600)]
        # Los rangos genéricos (cabo, sargento, inspector…) solo cuentan si el tramo es de
        # bomberos/emergencias y no de policía
        if categoria not in _CATEGORIAS_PROPIAS and (not _RE_TEMA.search(tramo) or "polic" in tramo):
            continue
        sist = next((nombre for nombre, p in _SISTEMAS if re.search(p, tramo)), "")
        plazas = _numero(m.group(1))
        # El mismo grupo puede salir en el título y en el texto: se junta y se queda con el sistema
        previo = next((i for i, g in enumerate(lista) if g[:2] == (plazas, categoria)), None)
        if previo is None:
            lista.append((plazas, categoria, sist))
        elif not lista[previo][2] and sist:
            lista[previo] = (plazas, categoria, sist)
    return lista


def sistema(texto: str, desde: int = 0) -> str:
    n = normalizar(texto)
    zona = n[desde : desde + 500] if desde else n[:3000]
    for nombre, patron in _SISTEMAS:
        if re.search(patron, zona):
            return nombre
    if desde:  # no estaba cerca del fragmento de las plazas: se mira todo
        return sistema(texto)
    return ""


# ------------------------------------------------------------------ plazos

_RE_PLAZO = re.compile(
    r"plazo (?:de|para la) presentacion de (?:solicitudes|instancias)[^.]{0,80}?"
    + _NUM + r"\s+(dias?|meses|mes)\s*(habiles|naturales)?([^.]{0,220})"
)
_RE_PLAZO_MES = re.compile(r"plazo (?:de|para la) presentacion de (?:solicitudes|instancias)[^.]{0,80}?\bun mes\b([^.]{0,220})")


def _festivos(anio: int) -> set[date]:
    """Festivos nacionales (los autonómicos y locales no se cuentan: el plazo es aproximado)."""
    a, b, c = anio % 19, anio // 100, anio % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes, dia = divmod(h + l - 7 * m + 114, 31)
    pascua = date(anio, mes, dia + 1)
    fijos = [(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)]
    return {date(anio, mm, dd) for mm, dd in fijos} | {pascua - timedelta(days=2)}  # Viernes Santo


def _habil(d: date) -> bool:
    return d.weekday() < 5 and d not in _festivos(d.year)


def sumar_dias(inicio: date, n: int, habiles: bool) -> date:
    """Último día de un plazo de n días contados desde el día siguiente a 'inicio'."""
    d, contados = inicio, 0
    while contados < n:
        d += timedelta(days=1)
        if not habiles or _habil(d):
            contados += 1
    while not _habil(d):  # si acaba en día inhábil, pasa al siguiente hábil (art. 30 Ley 39/2015)
        d += timedelta(days=1)
    return d


def sumar_mes(inicio: date) -> date:
    anio, mes = (inicio.year + (inicio.month == 12), inicio.month % 12 + 1)
    for dia in range(inicio.day, 0, -1):
        try:
            d = date(anio, mes, dia)
            break
        except ValueError:
            continue
    while not _habil(d):
        d += timedelta(days=1)
    return d


@dataclass
class Plazo:
    texto: str                 # "20 días hábiles desde el día siguiente a la publicación en el BOE"
    fin: date | None = None    # fecha límite, si se ha podido calcular


def plazo(texto: str, fuente: str, publicado: date | None) -> Plazo | None:
    n = normalizar(texto)
    m = _RE_PLAZO.search(n)
    if m:
        cantidad, unidad, tipo, resto = _numero(m.group(1)), m.group(2), m.group(3) or "", m.group(4)
        if cantidad is None:
            return None
        es_mes = unidad.startswith("mes")
    elif m := _RE_PLAZO_MES.search(n):
        cantidad, es_mes, tipo, resto = 1, True, "", m.group(1)
    else:
        return None

    if "boletin oficial del estado" in resto or "«boe»" in resto or " boe" in resto:
        referencia, desde_aqui = "el BOE", fuente == "BOE"
    elif "extracto" in resto:
        referencia, desde_aqui = "la publicación del extracto", False
    elif re.search(r"boletin oficial de (la provincia|la comunidad|canarias|aragon|navarra|la rioja|cantabria)"
                   r"|boletin oficial del (principado|pais vasco|territorio)|bop|bocm|borm|bopa|este (anuncio|edicto)", resto):
        referencia, desde_aqui = "este boletín", fuente != "BOE"
    else:
        referencia, desde_aqui = "la publicación", False

    if es_mes:
        descripcion = f"{cantidad} mes{'es' if cantidad > 1 else ''} desde {referencia}"
        fin = sumar_mes(publicado) if (desde_aqui and publicado and cantidad == 1) else None
    else:
        tipo = tipo or "habiles"
        descripcion = f"{cantidad} días {'hábiles' if tipo == 'habiles' else 'naturales'} desde {referencia}"
        fin = sumar_dias(publicado, cantidad, tipo == "habiles") if (desde_aqui and publicado) else None
    return Plazo(descripcion, fin)


# ------------------------------------------------------------------ examen

_MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]
_RE_EXAMEN = re.compile(
    r"(primer ejercicio|primera prueba|prueba (fisica|teorica|de conocimientos)|ejercicio|examen|las pruebas)"
    r"[^.]{0,120}?(\d{1,2}) de (" + "|".join(_MESES) + r") de (20\d\d)"
)


def fecha_examen(texto: str) -> date | None:
    m = _RE_EXAMEN.search(normalizar(texto))
    if not m:
        return None
    try:
        return date(int(m.group(5)), _MESES.index(m.group(4)) + 1, int(m.group(3)))
    except ValueError:
        return None


# --------------------------------------------------------------- organismo

_RE_ORGANISMO = re.compile(
    r"(?:excm[oa]\.?\s+|ilm[oa]\.?\s+|m\.\s*i\.\s+)?"
    r"(ayuntamiento|concello|ajuntament|udala|diputacion provincial|diputacion foral|diputacion|deputacion"
    r"|consorcio|cabildo insular|cabildo|consell insular|mancomunidad|agencia (?:provincial|regional|insular)"
    r"|servicio (?:provincial|regional|insular) de|comarca|entidad publica|organismo autonomo)"
    # Tiene que seguir "de X" (o del/da/do/d'): "Ayuntamiento Descargar…" no es un organismo
    r"(?:\s+[a-z]+){0,6}?\s+(?:de|del|da|do|de la|de las|de los|d')\s*[a-z][^,.;:()\n]{1,60}"
)
_RE_CORTE_ORG = re.compile(
    r" (por la que|por el que|referente|relativ[oa]|en relacion|sobre |de fecha|que |en materia"
    r"|para (cubrir|proveer|la cobertura|a cobertura|la provision|a provision|el acceso|o acceso|o ano|el ano)"
    r"|mediante|de \d|n[ºo°]|correspondiente|del ejercicio|convoca|rectificacion|modificacion|correccion|anuncio"
    r"|edicto|descargar|avda|avenida|calle|c/|bases|aprobacion|extracto|resolucion|decreto|acuerdo|ano \d|del ano)"
)
_MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y", "e", "da", "do", "das", "dos", "d'"}


def _bonito(nombre: str) -> str:
    """'AYUNTAMIENTO DE TOLEDO' -> 'Ayuntamiento de Toledo'."""
    if not nombre.isupper():
        return nombre[0].upper() + nombre[1:]
    palabras = nombre.lower().split()
    return " ".join(p if (i and p in _MINUSCULAS) else p.capitalize() for i, p in enumerate(palabras))
_SINONIMOS_ORG = [(r"^(concello|ajuntament|udala)\b", "ayuntamiento"), (r"^deputacion\b", "diputacion")]


def organismo(*textos: str) -> tuple[str, str]:
    """Organismo convocante: (clave normalizada, nombre para mostrar). Busca en el orden dado."""
    for texto in textos:
        if not texto:
            continue
        original = unicodedata.normalize("NFC", texto[:3000])
        n = normalizar(original)
        m = _RE_ORGANISMO.search(n)
        if not m:
            continue
        ini, fin = m.start(1), m.end()
        if c := _RE_CORTE_ORG.search(n, ini, fin):
            fin = c.start()
        clave = " ".join(n[ini:fin].split()).strip(" -")
        nombre = " ".join(original[ini:fin].split()).strip(" -")
        # "Ayuntamiento de" a secas no sirve, y más de 14 palabras suele ser texto arrastrado
        # (el del consorcio de Badajoz tiene 13)
        if len(clave.split()) < 3 or len(clave.split()) > 14 or clave.split()[-1] in _MINUSCULAS:
            continue
        for patron, sustituto in _SINONIMOS_ORG:
            clave = re.sub(patron, sustituto, clave)
        return clave, _bonito(nombre)
    return "", ""


CATEGORIAS_SEGUIMIENTO = {nombre for nombre, _ in _CATEGORIAS} - {"Protección civil"}


# -------------------------------------------------------------- todo junto

def analizar(r, texto: str = "") -> None:
    """Rellena en el Resultado los campos de análisis."""
    # El texto completo va primero: el extracto del informe está recortado y puede
    # cortar a medias la frase del plazo.
    base = f"{r.titulo}. {texto}" if texto else f"{r.titulo}. {r.extracto}"
    publicado = None
    if r.fecha:
        d, m, a = r.fecha.split("/")
        publicado = date(int(a), int(m), int(d))
    f = fase(r.titulo, r.fuente, texto or r.extracto)
    r.fase = f.clave
    grupos = puestos(base)
    if grupos:
        # El grupo principal: el de acceso libre si lo hay (es el que interesa a quien empieza)
        principal = next((g for g in grupos if g[2] == "Acceso libre"), grupos[0])
        r.plazas, r.categoria, r.sistema = principal
        r.puestos = grupos if len(grupos) > 1 else []
    else:
        plazas, categoria, pos = plazas_y_categoria(base)
        conocida = any(categoria == nombre for nombre, _ in _CATEGORIAS)
        if f.clave in ("plazo", "bases", "admitidos", "examen", "resultados") or conocida:
            r.plazas, r.categoria = plazas, categoria
        r.sistema = sistema(base, pos)
    p = plazo(base, r.fuente, publicado)
    if p and f.clave in ("plazo", "bases", "oep", "otros"):
        r.plazo = p.texto
        r.plazo_fin = p.fin
        if p.fin and f.clave in ("bases", "otros") and r.fuente == "BOE":
            r.fase = "plazo"
    r.examen = fecha_examen(base) if f.clave in ("examen", "admitidos", "bases", "plazo") else None
    r.org_clave, r.org_nombre = organismo(r.titulo, r.seccion, texto or r.extracto)
