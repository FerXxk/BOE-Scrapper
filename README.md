# BOE-Scrapper

> Alertas por palabras clave sobre el BOE y los boletines provinciales, pensadas para quien prepara oposiciones.

Cada día revisa el **BOE** y **37 boletines provinciales (BOP)**, se queda con lo que coincide con tus palabras y te deja un informe HTML que responde a tres preguntas: qué ha salido, en qué fase está cada proceso y qué tienes que hacer.

El repositorio viene configurado para **oposiciones de bombero**, pero sirve para cualquier tema: policía local, una normativa sectorial, subvenciones… Solo hay que cambiar las palabras en `config.py`.

## Qué hace

- **Busca dentro del texto, no solo en el título.** En el BOE, las convocatorias locales tienen títulos genéricos (*"…referente a la convocatoria para proveer varias plazas"*). El script abre esos anuncios y busca dentro.
- **Lee los boletines provinciales**, donde se publican las bases completas: con feeds RSS, APIs ocultas de cada web, páginas HTML o el PDF del día.
- **Clasifica cada resultado** por fase del proceso: plazo abierto, bases, admitidos, examen, resultados…
- **Saca los datos clave:** número de plazas, categoría, sistema de acceso, **fecha límite de solicitud** y fecha de examen.
- **Oculta lo que no sirve** a quien se presenta desde fuera: promoción interna, libre designación y traslados.
- **Sigue cada convocatoria** a lo largo del tiempo, desde las bases hasta el nombramiento, con el siguiente paso esperado.
- **Avisa si cambia una ley de tu temario**, con enlace al texto vigente, y de las que están derogadas.

## Ejemplo

Extracto (recortado) de ejecuciones reales de finales de noviembre de 2026, con el `config.py` del repositorio:

```text
[Cambio en el temario] RD 2267/2004, seguridad contra incendios en establecimientos industriales:
    Esta norma está DEROGADA. Última referencia: SE DEROGA … por Real Decreto 164/2025
[Plazo de solicitud abierto] [BOE 24/11/2026] Resolución … del Ayuntamiento de La Oliva (Las Palmas) …
    → 5 Bombero/a-conductor/a (Acceso libre) + 5 Cabo (Promoción interna) + 1 Sargento (Promoción interna)
      · solicitudes hasta 23/12/2026
[Admitidos y excluidos] [BOP Toledo 01/12/2026] … 8 plazas de Bombero-Conductor del Ayuntamiento de Toledo
    → Bombero/a-conductor/a · 8 plaza(s) · Acceso libre · examen 12/12/2026
[Admitidos y excluidos] [BOP Jaén 01/12/2026] … Consorcio SPEIS Sierra de Cazorla … dos plazas … Bombera/o
    → Bombero/a · 2 plaza(s) · Acceso libre
13 novedad(es) (y 7 ocultada(s) por su sistema de acceso). Informe: informes/bomberos-20261201-1452.html
```

El informe HTML ordena lo mismo con cajas arriba para los **cambios en el temario**, los **plazos abiertos** (por fecha límite) y los **próximos exámenes**.

## Inicio rápido

Necesitas [Docker](https://www.docker.com/). Desde la carpeta del proyecto:

```bash
docker build -t boe-scrapper .
docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

En PowerShell, usa `${PWD}` en lugar de `$PWD`. El informe aparece en `informes/`.

Más opciones, uso sin Docker y cómo programarlo cada día: [docs/INSTALACION.md](docs/INSTALACION.md).

## Qué genera

| Archivo | Contenido |
|---|---|
| `informes/bomberos-AAAAMMDD-HHMM.html` | Informe de la ejecución, agrupado por fase |
| `informes/convocatorias.html` | Todas las convocatorias en seguimiento, con su línea de tiempo |
| `informes/temario.html` | Estado de cada ley del temario: texto vigente y últimas modificaciones |
| `data/vistos.json` | Lo ya avisado, para no repetirlo |
| `data/convocatorias.json` | Historia de cada convocatoria |
| `data/temario.json` | Modificaciones conocidas de cada ley del temario |

Monta siempre la carpeta `data/` como volumen: sin ella, cada ejecución empieza de cero.

## Cómo funciona

```text
 BOE (API de datos abiertos)          37 BOP (RSS, APIs, HTML, PDF)
             │                                     │
             └──────────────┬──────────────────────┘
                            ▼
   ¿Coincide el título?  ── no ──▶  ¿Parece empleo público? ── sí ──▶ abre el texto y busca
                            │
                            ▼
   Análisis: fase · plazas · sistema · plazo · examen · organismo
                            ▼
   Oculta sistemas que no interesan  ·  Seguimiento por convocatoria
                            ▼
   Cambios en las leyes del temario (BOE del día + legislación consolidada)
                            ▼
   Informe del día  +  convocatorias.html  +  temario.html
```

Todo funciona con reglas sobre el texto, sin IA ni claves de API. Solo usa fuentes públicas.

## Documentación

| Guía | Para qué |
|---|---|
| [Instalación y uso](docs/INSTALACION.md) | Docker, Python, opciones de línea de comandos y ejecución diaria |
| [Configuración](docs/CONFIGURACION.md) | Palabras clave, zonas, sistemas ocultos, temario y ejemplos para otros temas |
| [Funciones para opositores](docs/OPOSITORES.md) | Fases, plazos, seguimiento de convocatorias y aviso de cambios en el temario |
| [Boletines provinciales](docs/BOLETINES.md) | Qué boletines se leen, cuáles no y cómo añadir uno nuevo |

## Estructura

```text
config.py            Lo que tienes que tocar: palabras, zonas, temario…
fuentes_bop.py       Cada boletín provincial y cómo se lee
main.py              Punto de entrada y opciones de línea de comandos
buscador/
  boe.py             Sumario diario del BOE
  bop.py             Lectores de boletines provinciales (feed, HTML, JSON, PDF)
  analisis.py        Fase, plazas, sistema, plazo, examen y organismo
  seguimiento.py     Línea de tiempo de cada convocatoria
  temario.py         Cambios en las leyes del temario
  informe.py         Informe HTML
  comun.py           HTTP, texto de HTML y PDF, filtro de palabras
docs/                Guías detalladas
```

## Tecnología

| Pieza | Uso |
|---|---|
| Python 3.12 (imagen `python:3.12-slim`) | Lenguaje |
| `requests` | Descargas, con reintentos |
| `feedparser` | Feeds RSS y Atom |
| `beautifulsoup4` | Páginas HTML con selectores CSS |
| `pypdf` | Texto de los PDF |
| Docker | Ejecución sin instalar nada más |

## Limitaciones

- **Fechas límite aproximadas:** no descuentan festivos autonómicos ni locales. Comprueba siempre el boletín original.
- **Boletines que no se leen:** 4 están bloqueados para scripts (Almería, Ciudad Real, Guadalajara, Melilla). Galicia y el País Vasco están excluidos por defecto, por el requisito de idioma. Ver [docs/BOLETINES.md](docs/BOLETINES.md).
- **Webs que cambian:** si un portal se rediseña, su lector puede dejar de funcionar. El informe lo indica al final.
- **Hay que ejecutarlo a diario:** algunos boletines solo muestran el último número.

## Licencia

_No se ha especificado una licencia._
