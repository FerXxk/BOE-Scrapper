# BOE-Scrapper

Alertas por palabras clave sobre los boletines oficiales españoles. Cada día revisa el **BOE** y los **boletines provinciales (BOP)**, se queda solo con lo que coincide con tus palabras y te genera un informe HTML con enlaces.

Sirve para seguir cualquier tema: oposiciones de un cuerpo concreto, normativa de un sector, subvenciones, licitaciones… Tú defines las palabras en `config.py`.

> **Por qué no basta con las alertas del BOE:** las alertas por correo de *Mi BOE* filtran por el título, pero muchos anuncios tienen títulos genéricos (*"Resolución del Ayuntamiento de X, referente a la convocatoria para proveer varias plazas"*). Lo que buscas está dentro del texto. Este script abre esos anuncios y busca dentro. Además, el BOE no incluye los boletines provinciales, que es donde se publican las bases completas.

## Cómo funciona

```
          ┌────────────── config.py ──────────────┐
          │ días · palabras · secciones · provincias │
          └──────────────────┬───────────────────────┘
                             │
   BOE (API datos abiertos)  │   BOP (feeds RSS/Atom)
   sumario de cada día ──────┼────── últimos anuncios
                             ▼
               1. ¿Coincide el título o el resumen?  ──sí──┐
                             │ no                          │
               2. ¿Título genérico / parece relevante?     │
                             │ sí                          │
               3. Abre el texto (HTML o PDF) y busca  ─sí──┤
                                                           ▼
                        Quita lo ya avisado (data/vistos.json)
                                           │
                                      informe HTML
```

1. **BOE.** Descarga el sumario de cada día con la [API de datos abiertos del BOE](https://www.boe.es/datosabiertos/), que es pública y no necesita clave. Revisa las secciones que configures y busca tus palabras en el título de cada disposición. En la sección *II.B Oposiciones y concursos*, los anuncios de ayuntamientos, diputaciones y comunidades autónomas tienen títulos genéricos, así que abre su texto completo y busca dentro.
2. **BOP.** Lee los feeds RSS/Atom de los boletines provinciales y autonómicos que aparecen en `fuentes_bop.py`. Busca primero en el título y el resumen. Si no hay coincidencia pero el anuncio parece relevante (por ejemplo, contiene "convocatoria", "plaza", "bases"…), abre la página o el PDF y busca en el texto.
3. **Filtro.** No distingue mayúsculas ni tildes: `extincion` encuentra *Extinción*. Las palabras de `EXCLUIR` descartan falsos positivos.
4. **Sin repeticiones.** Lo que ya te ha avisado se guarda en `data/vistos.json`, así que cada ejecución solo muestra novedades.
5. **Salida.** Genera un informe HTML en `informes/`, agrupado por boletín, con el enlace, el PDF y el trozo de texto donde aparece la palabra. Si algún boletín falla, lo indica al final del informe.

## Configuración

Todo se ajusta en [`config.py`](config.py):

| Opción | Para qué sirve |
|---|---|
| `TEMA` | Nombre del tema; aparece en el título y en el nombre del informe |
| `DIAS` | Cuántos días hacia atrás revisar (también con `--dias`) |
| `PALABRAS_TITULO` | Palabras que se buscan en títulos y resúmenes |
| `PALABRAS_TEXTO` | Palabras que se buscan en el texto completo de los anuncios con título genérico (conviene que sean más concretas) |
| `EXCLUIR` | Palabras que descartan un resultado |
| `SECCIONES_BOE` | Secciones del BOE: `1` disposiciones generales, `2B` oposiciones, `3` otras disposiciones, `5A` contratación… |
| `BOE_DEPARTAMENTOS_TEXTO_COMPLETO` | Departamentos de II.B cuyo texto se abre siempre |
| `PROVINCIAS` | Limita los BOP a ciertas provincias (vacío = todas) |
| `BOP_LEER_TEXTO` | Abrir el texto de los anuncios de BOP (encuentra más, pero tarda más) |

Las palabras son expresiones regulares de Python: `bomber[oa]s?` encuentra *bombero*, *bombera*, *bomberos*…

Para añadir o desactivar un boletín, edita `fuentes_bop.py` (por ejemplo, `"activo": False`).

## Ejemplo de uso: oposiciones y normativa de bomberos

El `config.py` que viene en el repo está preparado para este caso:

```python
TEMA = "Bomberos"
DIAS = 3

PALABRAS_TITULO = [r"bomber[oa]s?", r"extincion de incendios", r"salvamento",
                   r"proteccion civil", r"incendios forestales", ...]
PALABRAS_TEXTO  = [r"bomber[oa]s?", r"extincion de incendios", r"salvamento y extincion"]

SECCIONES_BOE = ["1", "2B", "3"]   # normativa + oposiciones + otras disposiciones
```

Resultado real con el BOE del 23 al 27 de noviembre de 2026: **6 convocatorias de bombero** (Almería, La Oliva, Diputación de Cáceres, Agencia de Extinción de Incendios de Granada, Palencia…). Solo una tenía la palabra en el título; las otras cinco estaban dentro del texto.

Otros ejemplos de configuración:

```python
# Policía local
TEMA = "Policía local"
PALABRAS_TITULO = [r"polic[ií]a local", r"agentes? de (la )?polic[ií]a"]
PALABRAS_TEXTO  = [r"polic[ií]a local"]

# Normativa de autoconsumo eléctrico
TEMA = "Autoconsumo"
SECCIONES_BOE = ["1", "3"]
PALABRAS_TITULO = [r"autoconsumo", r"fotovoltaic", r"comunidades? energ[eé]ticas?"]
LEER_BOP = False
```

## Uso con Docker

```bash
docker build -t boe-scrapper .
docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

En PowerShell usa `${PWD}` en lugar de `$PWD`. Los volúmenes sirven para conservar los informes y la lista de anuncios ya avisados entre ejecuciones.

Opciones:

```bash
docker run --rm boe-scrapper --dias 7                    # última semana
docker run --rm boe-scrapper --hasta 2026-11-27 --dias 5 # un periodo concreto
docker run --rm boe-scrapper --solo-boe                  # sin boletines provinciales
docker run --rm boe-scrapper --solo-bop                  # solo boletines provinciales
docker run --rm boe-scrapper --todo                      # incluir lo ya avisado
docker run --rm boe-scrapper -v                          # modo detallado
```

Si cambias `config.py`, vuelve a ejecutar `docker build` o monta el archivo con `-v "$PWD/config.py:/app/config.py"`.

## Uso sin Docker

Necesitas Python 3.10 o superior.

```bash
pip install -r requirements.txt
python main.py --dias 3
```

## Programarlo cada día

- **Windows:** en el Programador de tareas, crea una tarea que ejecute `docker run --rm -v ... boe-scrapper` a las 9:00, de lunes a sábado (el BOE no se publica los domingos).
- **Linux o servidor:** con `cron`: `0 9 * * 1-6 cd /ruta/BOE-Scrapper && docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper`.

## Estructura

```
config.py          ← lo que tienes que tocar
fuentes_bop.py     ← lista de feeds de boletines provinciales
main.py            ← punto de entrada y opciones de línea de comandos
buscador/
  boe.py           ← lectura del sumario del BOE
  bop.py           ← lectura de feeds RSS/Atom de los BOP
  comun.py         ← HTTP, extracción de texto (HTML/PDF) y filtro de palabras
  informe.py       ← informe HTML
```

## Boletines provinciales soportados

Comprobado el 01/12/2026: solo **13 de los 52** boletines (50 provincias más Ceuta y Melilla) tienen un feed o una API que se pueda leer. 11 están activos:

| Boletín | Cómo se lee |
|---|---|
| BOP Badajoz, BORM Murcia, BOP Valladolid | Feed con un elemento por anuncio y título descriptivo |
| BOP Barcelona, BOB Bizkaia, BOP Ávila, BOCM Madrid | Feed por anuncio; el asunto va en el resumen (Barcelona, en catalán) |
| BOC Cantabria | Feed de la sección "Oposiciones y Concursos" |
| BOP Ourense | API JSON del portal (sin documentar) |
| BOP Palencia, BOIB Illes Balears | Feed de boletines completos: se abren sus PDF y se busca dentro |

Desactivados: **Guadalajara** (su feed pesa unos 50 MB y bloquea la IP tras unas pocas descargas) y **Melilla** (los enlaces de su feed devuelven 404).

Sin feed ni API: el resto, entre ellos Sevilla, Málaga, Cádiz, Valencia, Zaragoza, Asturias y Navarra. La lista completa, con el motivo de cada uno, está en `SIN_FEED`, en [`fuentes_bop.py`](fuentes_bop.py).

Con las palabras del ejemplo, una ejecución de 3 días tarda unos 45 segundos.

## Limitaciones

- No todos los BOP tienen RSS o API. Los que no tienen no se pueden leer (en `fuentes_bop.py` se indica cuáles y por qué).
- Si un boletín publica en catalán, gallego o euskera, añade las palabras en ese idioma (el ejemplo ya incluye "bomber", "extinció d'incendis" y "suhiltzaile").
- En los boletines completos (Palencia, BOIB), el resultado enlaza al PDF del boletín o de la sección, no al anuncio concreto.
- Algunos boletines solo publican PDF escaneados. Sin texto, no se puede buscar dentro.
- El BOE solo publica un extracto de las convocatorias locales; las bases completas están en el BOP o en el boletín autonómico. Comprueba siempre plazos y requisitos en el boletín original.
- Los feeds de los BOP solo muestran los últimos anuncios. Si revisas muchos días hacia atrás, en los boletines con mucho volumen pueden faltar los más antiguos.
