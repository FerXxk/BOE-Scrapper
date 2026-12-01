"""Utilidades compartidas: HTTP, normalización de texto y filtro de palabras."""
from __future__ import annotations

import html
import io
import logging
import re
import time
import unicodedata
from dataclasses import dataclass, field

import requests

log = logging.getLogger("boe-scrapper")

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 BOE-Scrapper/1.0"
)


@dataclass
class Resultado:
    fuente: str          # "BOE" o "BOP Sevilla"…
    fecha: str           # dd/mm/aaaa
    seccion: str
    organismo: str
    titulo: str
    url: str
    id: str
    url_pdf: str = ""
    motivo: str = ""     # "título" o "texto"
    extracto: str = ""
    # Análisis para opositores (buscador/analisis.py)
    fase: str = "otros"
    categoria: str = ""
    plazas: int | None = None
    sistema: str = ""
    plazo: str = ""
    plazo_fin: object = None   # date
    examen: object = None      # date
    puestos: list = field(default_factory=list)   # [(plazas, categoría, sistema)] si hay varios grupos
    org_clave: str = ""        # organismo convocante normalizado (para el seguimiento)
    org_nombre: str = ""
    oculto: bool = False       # sistema de acceso en OCULTAR_SISTEMAS


@dataclass
class Http:
    timeout: int = 30
    pausa: float = 0.0
    sesion: requests.Session = field(default_factory=requests.Session)

    def __post_init__(self) -> None:
        self.sesion.headers["User-Agent"] = USER_AGENT
        # Un reintento si el servidor corta la conexión o da un error temporal.
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry

        reintento = Retry(total=2, connect=2, read=1, backoff_factor=1.5,
                          status_forcelist=(502, 503, 504), allowed_methods=None, raise_on_status=False)
        adaptador = HTTPAdapter(max_retries=reintento, pool_maxsize=32)
        self.sesion.mount("https://", adaptador)
        self.sesion.mount("http://", adaptador)

    def get(self, url: str, accept: str = "*/*", timeout: int | None = None) -> requests.Response:
        r = self.sesion.get(url, headers={"Accept": accept}, timeout=timeout or self.timeout)
        r.raise_for_status()
        if self.pausa:
            time.sleep(self.pausa)
        return r

    def html(self, url: str) -> str:
        r = self.get(url)
        r.encoding = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else r.apparent_encoding
        return r.text

    def texto(self, url: str, max_paginas: int = 40) -> str:
        """Descarga una página o PDF y devuelve su texto plano."""
        r = self.get(url, timeout=max(self.timeout, 60))
        tipo = r.headers.get("Content-Type", "").lower()
        if "pdf" in tipo or r.content[:4] == b"%PDF":
            return texto_pdf(r.content, max_paginas)
        r.encoding = r.encoding if r.encoding and r.encoding.lower() != "iso-8859-1" else r.apparent_encoding
        return limpiar_html(r.text)


def texto_pdf(datos: bytes, max_paginas: int = 40) -> str:
    try:
        from pypdf import PdfReader

        lector = PdfReader(io.BytesIO(datos))
        return " ".join((p.extract_text() or "") for p in lector.pages[:max_paginas])
    except Exception as e:  # PDF escaneado, cifrado, etc.
        log.debug("No se pudo leer PDF: %s", e)
        return ""


_RE_SCRIPTS = re.compile(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>")
_RE_TAGS = re.compile(r"<[^>]+>")
_RE_ESPACIOS = re.compile(r"\s+")


def limpiar_html(s: str) -> str:
    s = _RE_SCRIPTS.sub(" ", s or "")
    s = _RE_TAGS.sub(" ", s)
    return _RE_ESPACIOS.sub(" ", html.unescape(s)).strip()


def normalizar(s: str) -> str:
    """Minúsculas y sin tildes, para que 'extincion' encuentre 'Extinción'."""
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


class Filtro:
    def __init__(self, titulo: list[str], texto: list[str], excluir: list[str]):
        self.titulo = self._compilar(titulo)
        self.texto = self._compilar(texto)
        self.excluir = self._compilar(excluir) if excluir else None

    @staticmethod
    def _compilar(patrones: list[str]) -> re.Pattern:
        return re.compile("(" + "|".join(normalizar(p) for p in patrones) + ")")

    def _excluido(self, s: str) -> bool:
        return bool(self.excluir and self.excluir.search(normalizar(s)))

    def en_titulo(self, s: str) -> bool:
        return bool(self.titulo.search(normalizar(s))) and not self._excluido(s)

    def en_texto(self, s: str, con_titulo: bool = False) -> str | None:
        """Devuelve un extracto alrededor de la coincidencia, o None.
        con_titulo=True busca también las palabras de título (para sumarios)."""
        plano = unicodedata.normalize("NFC", _RE_ESPACIOS.sub(" ", s or ""))
        norm = normalizar(plano)  # misma longitud que plano en NFC (solo quita tildes)
        patrones = (self.texto, self.titulo) if con_titulo else (self.texto,)
        for patron in patrones:
            for m in patron.finditer(norm):
                ini = max(0, m.start() - 180)
                extracto = plano[ini : ini + 420].strip()
                if not self._excluido(extracto):
                    return "…" + extracto + "…"
        return None
