# BOE-Scrapper

Alertas por palabras clave sobre los boletines oficiales españoles. Cada día revisa el **BOE** y los **boletines provinciales (BOP)**, se queda solo con lo que coincide con tus palabras y te genera un informe HTML con enlaces.

Sirve para seguir cualquier tema: oposiciones de un cuerpo concreto, normativa de un sector, subvenciones, licitaciones… Tú defines las palabras en `config.py`.

> **Por qué no basta con las alertas del BOE:** las alertas por correo de *Mi BOE* filtran por el título, pero muchos anuncios tienen títulos genéricos (*"Resolución del Ayuntamiento de X, referente a la convocatoria para proveer varias plazas"*). Lo que buscas está dentro del texto. Este script abre esos anuncios y busca dentro. Además, el BOE no incluye los boletines provinciales, que es donde se publican las bases completas.

## Cómo funciona

```
          ┌────────────── config.py ──────────────┐
          │ días · palabras · comunidades · provincias │
          └──────────────────┬───────────────────────┘
                             │
   BOE (API datos abiertos)  │   37 BOP (RSS, APIs, HTML, PDF)
   sumario de cada día ──────┼────── anuncios de cada día
                             ▼
               1. ¿Coincide el título o el resumen?  ──sí──┐
                             │ no                          │
               2. ¿Título genérico / parece relevante?     │
                             │ sí                          │
               3. Abre el texto (HTML o PDF) y busca  ─sí──┤
                                                           ▼
                        Quita lo ya avisado (data/vistos.json)
                                           │
              Análisis: fase, plazas, sistema, plazo, examen, organismo
                                           │
            Oculta promoción interna, libre designación y traslados
                                           │
          Seguimiento de cada convocatoria (data/convocatorias.json)
                                           │
         Cambios en las leyes del temario (BOE + legislación consolidada)
                                           │
            informe HTML del día + convocatorias.html + temario.html
```

1. **BOE.** Descarga el sumario de cada día con la [API de datos abiertos del BOE](https://www.boe.es/datosabiertos/), que es pública y no necesita clave. Revisa las secciones que configures y busca tus palabras en el título de cada disposición. En la sección *II.B Oposiciones y concursos*, los anuncios de ayuntamientos, diputaciones y comunidades autónomas tienen títulos genéricos, así que abre su texto completo y busca dentro.
2. **BOP.** Lee los boletines provinciales y autonómicos de `fuentes_bop.py`, cada uno como se pueda: su feed RSS, la API interna de su web, la lista de anuncios en HTML o el PDF completo del día. Busca primero en el título y el resumen. Si no hay coincidencia pero el anuncio parece relevante (por ejemplo, contiene "convocatoria", "plaza", "bases"…), abre la página o el PDF y busca en el texto.
3. **Filtro.** No distingue mayúsculas ni tildes: `extincion` encuentra *Extinción*. Las palabras de `EXCLUIR` descartan falsos positivos.
4. **Sin repeticiones.** Lo que ya te ha avisado se guarda en `data/vistos.json`, así que cada ejecución solo muestra novedades.
5. **Análisis.** Clasifica cada resultado por fase del proceso selectivo y saca los datos clave (ver abajo).
6. **Filtros para opositores.** Oculta los sistemas de acceso que no sirven a quien se presenta desde fuera y agrupa los anuncios de cada convocatoria en una línea de tiempo (ver abajo).
7. **Salida.** Genera un informe HTML en `informes/`, agrupado por fase, con el enlace, el PDF y el trozo de texto donde aparece la palabra, y actualiza `informes/convocatorias.html`. Si algún boletín falla, lo indica al final del informe.

## Análisis para opositores

Cada resultado se analiza con reglas sobre su título y su texto (sin IA de pago):

- **Fase del proceso.** El informe se agrupa así, por este orden: plazo de solicitud abierto, bases/convocatoria, oferta de empleo público, admitidos y excluidos, tribunal/fecha de examen, resultados, nombramientos, correcciones de errores, recursos judiciales y "normativa y otros".
- **Plazas, categoría y sistema.** Por ejemplo "8 plazas · Bombero/a-conductor/a · Acceso libre". Si un anuncio convoca varios grupos, salen todos: *5 × Bombero/a-conductor/a (acceso libre) + 5 × Cabo (promoción interna) + 1 × Sargento (promoción interna)*. Los rangos genéricos (cabo, sargento…) solo cuentan si el fragmento es de bomberos y no de policía. Si la plaza no es de bombero (por ejemplo, un técnico de SIG en un anuncio firmado por el jefe de incendios), se muestra su nombre literal para que se vea a simple vista.
- **Plazo de solicitud.** Se lee la frase "plazo de presentación de solicitudes…" (no los plazos de recurso). Cuando el plazo cuenta desde la propia publicación, por ejemplo los extractos del BOE, se calcula la **fecha límite**: días hábiles sin sábados, domingos ni festivos nacionales. Si cuenta desde un extracto que aún no ha salido, se indica tal cual ("15 días hábiles desde la publicación del extracto").
- **Fecha de examen**, si aparece en el texto ("el primer ejercicio se realizará el 12 de diciembre de 2026").

Arriba del informe salen dos cajas: **plazos de solicitud abiertos**, ordenados por fecha límite, y **próximos exámenes**.

> Los plazos son aproximados: no descuentan festivos autonómicos ni locales. Compruébalos siempre en el boletín original.

### Ocultar lo que no sirve a quien se presenta desde fuera

Por defecto no salen en el informe principal los resultados de **promoción interna**, **libre designación** y **traslados/movilidad**. Van plegados al final del informe ("Ocultados N resultados…"), por si quieres echarles un vistazo. Si un anuncio convoca varios grupos y alguno es de acceso libre, se muestra; por ejemplo, La Oliva: 5 bomberos por acceso libre, más cabos y sargento por promoción interna.

Se configura con `OCULTAR_SISTEMAS` en `config.py`: quita o añade sistemas, o deja la lista vacía para verlo todo. Para una ejecución suelta sin ocultar nada, usa `--sin-ocultar`.

### Seguimiento de cada convocatoria

Una convocatoria es un organismo más una categoría, por ejemplo *Ayuntamiento de Toledo · Bombero/a-conductor/a*. Cada anuncio que encuentra el script se añade a su convocatoria, aunque salga en otro boletín u otro día: las bases en el BOP, el extracto en el BOE, la lista de admitidos, el examen… Todo se guarda en `data/convocatorias.json`, así que la historia se va completando ejecución tras ejecución.

- El informe del día incluye la sección **Seguimiento de convocatorias**, con las convocatorias que han tenido novedades: la línea de tiempo completa, la fase actual, la fecha límite y el examen si se conocen, y el **siguiente paso esperado** (por ejemplo, "Lista definitiva de admitidos / fecha del examen").
- `informes/convocatorias.html` se rehace en cada ejecución con **todas** las convocatorias en seguimiento; las terminadas (con nombramientos) van al final.
- "Concello", "Ajuntament" y "Udala" cuentan como "Ayuntamiento", y "Bombero/a" y "Bombero/a-conductor/a" como la misma categoría. Así se juntan, por ejemplo, las bases de un concello en el BOP con su extracto en el BOE.
- Solo se siguen procesos de categorías de bombero y emergencias con un organismo reconocible. Los boletines enteros y las páginas de sumario no se siguen, porque no se sabe de qué organismo son.

Se desactiva con `SEGUIMIENTO = False`. Para empezar de cero, borra `data/convocatorias.json`.

### Aviso de cambios en el temario

El temario de una oposición se basa en leyes concretas, y esas leyes se modifican. En el examen se pregunta por la versión **vigente** (normalmente a la fecha de la convocatoria), así que conviene enterarse cuando cambia algo de lo que estudias.

En `TEMARIO` (en `config.py`) pones las leyes de tu temario con su identificador del BOE. Es el que aparece en la dirección de la ley: `https://www.boe.es/buscar/act.php?id=BOE-A-2015-10565` → `"BOE-A-2015-10565"`. El script avisa de dos formas:

1. **El mismo día, en el BOE:** si sale una norma cuyo título modifica, deroga o refunde una ley del temario (por ejemplo, *"Real Decreto…, por el que se modifica el Código Técnico de la Edificación, aprobado por el Real Decreto 314/2006"*). Los títulos que solo *citan* la ley, como un convenio "de conformidad con la Ley 40/2015", no cuentan.
2. **Con la legislación consolidada del BOE:** el BOE mantiene la lista de normas que han modificado cada ley y qué artículo cambia cada una. El script guarda la lista en `data/temario.json` y avisa de las nuevas, por ejemplo *"Ley 39/2015: SE AÑADE la disposición adicional 9, por Real Decreto-ley 6/2024"*. También avisa si una ley del temario está **derogada**, con la norma que la deroga.

Los avisos salen en una caja morada arriba del informe, con enlace a la norma que cambia la ley y al **texto vigente**. Además, `informes/temario.html` muestra el estado de todas las leyes: enlace al texto vigente, fecha de su versión consolidada y últimas modificaciones.

La primera ejecución solo guarda el estado de cada ley y avisa de las derogadas; a partir de ahí, avisa de cada cambio nuevo. La lista que viene es un ejemplo para bomberos (parte general y específica). Ya en la primera prueba detectó que dos clásicos de estos temarios están derogados: el RD 2267/2004 (por el RD 164/2025) y el RD 393/2007 (dejado sin efecto por la Orden INT/1068/2026). Cámbiala por el temario de tu convocatoria y añade la normativa autonómica de tu comunidad.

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
| `COMUNIDADES` | Limita los BOP a ciertas comunidades autónomas (vacío = todas) |
| `PROVINCIAS` | Limita los BOP a ciertas provincias; se suma a `COMUNIDADES` (vacío = todas) |
| `EXCLUIR_COMUNIDADES` | Comunidades que no se leen nunca. Por defecto Galicia y País Vasco (ver abajo) |
| `BOP_LEER_TEXTO` | Abrir el texto de los anuncios de BOP (encuentra más, pero tarda más) |
| `OCULTAR_SISTEMAS` | Sistemas de acceso que se ocultan. Por defecto promoción interna, libre designación y traslados |
| `SEGUIMIENTO` | Agrupar los anuncios de cada convocatoria en una línea de tiempo |
| `AVISO_TEMARIO` / `TEMARIO` | Avisar de cambios en las leyes del temario (lista de leyes con su id del BOE) |

Las palabras son expresiones regulares de Python: `bomber[oa]s?` encuentra *bombero*, *bombera*, *bomberos*…

Para limitar los boletines provinciales a una zona:

```python
COMUNIDADES = ["Andalucía", "Extremadura"]   # todas sus provincias
PROVINCIAS = ["Toledo", "Madrid"]            # y además estas
```

Las dos listas se suman. Mayúsculas, tildes y guiones dan igual, y se admiten nombres alternativos ("Euskadi", "Comunidad Valenciana", "Baleares", "Vizcaya", "La Coruña"…). Si escribes un nombre que no existe, el script avisa y enseña los válidos. El filtro solo afecta a los BOP; el BOE es nacional y se sigue leyendo entero (para no leerlo, `LEER_BOE = False`).

**Comunidades con lengua cooficial.** Por defecto no se leen los boletines de **Galicia** (A Coruña, Lugo, Ourense, Pontevedra) ni del **País Vasco** (Álava, Bizkaia, Gipuzkoa), porque en sus oposiciones se suele exigir o puntuar el gallego o el euskera. Los de Cataluña ya no están en `fuentes_bop.py`. Navarra sí se lee, porque su boletín se publica en castellano. Del BOE también se descartan los anuncios cuyo título delata un organismo de esas comunidades, como "Ayuntamiento de Narón (A Coruña)" o "Xunta de Galicia". Para leerlas, quítalas de `EXCLUIR_COMUNIDADES`.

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

En PowerShell usa `${PWD}` en lugar de `$PWD`. Los volúmenes sirven para conservar entre ejecuciones los informes, la lista de anuncios ya avisados y el seguimiento de las convocatorias.

Opciones:

```bash
docker run --rm boe-scrapper --dias 7                    # última semana
docker run --rm boe-scrapper --hasta 2026-11-27 --dias 5 # un periodo concreto
docker run --rm boe-scrapper --solo-boe                  # sin boletines provinciales
docker run --rm boe-scrapper --solo-bop                  # solo boletines provinciales
docker run --rm boe-scrapper --todo                      # incluir lo ya avisado
docker run --rm boe-scrapper --sin-ocultar               # no ocultar promoción interna, etc.
docker run --rm boe-scrapper --no-guardar                # no actualizar data/ (pruebas)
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
fuentes_bop.py     ← boletines provinciales: dirección y cómo leer cada uno
main.py            ← punto de entrada y opciones de línea de comandos
buscador/
  boe.py           ← lectura del sumario del BOE
  bop.py           ← lectura de los BOP (feeds, HTML, JSON, PDF)
  analisis.py      ← fase del proceso, plazas, sistema, plazo, examen y organismo
  seguimiento.py   ← línea de tiempo de cada convocatoria (data/convocatorias.json)
  temario.py       ← aviso de cambios en las leyes del temario (data/temario.json)
  comun.py         ← HTTP, extracción de texto (HTML/PDF) y filtro de palabras
  informe.py       ← informe HTML
```

## Boletines provinciales soportados

Comprobado el 01/12/2026. De los 52 boletines (50 provincias más Ceuta y Melilla) se excluyen los cuatro en catalán (Barcelona, Girona, Lleida y Tarragona). De los 48 restantes, **44 se pueden leer**. Por defecto se leen **37**, porque `EXCLUIR_COMUNIDADES` deja fuera los 4 de Galicia y los 3 del País Vasco (marcados con *):

| Cómo se lee | Boletines |
|---|---|
| Feed RSS/Atom por anuncio | Badajoz, Murcia, Valladolid, Bizkaia*, Ávila, Madrid (BOCM), Cantabria (solo oposiciones) |
| API de su web | Ourense*, Huelva, Cáceres (trae el texto completo de cada anuncio), León (buscador AJAX) |
| Lista de anuncios en HTML, por fecha | Sevilla, Granada, Huesca, Córdoba, Jaén, Toledo, Salamanca, Soria, Burgos, Asturias, La Rioja, Gipuzkoa*, A Coruña*, Pontevedra*, Cuenca |
| Lista en HTML, por nº de boletín | Navarra (los 3 últimos, para no perder los extraordinarios) |
| Lista en HTML, solo el último boletín | Teruel, Zamora, Álava*, Málaga, Castellón |
| Página de sumario completa (se busca en su texto) | Cádiz, Zaragoza, Albacete, Lugo*, Las Palmas, Santa Cruz de Tenerife |
| Boletín completo en PDF | Valencia, Alicante (se deduce el nº de boletín), Segovia, Ceuta, Palencia e Illes Balears |

Los marcados como **"solo el último boletín"** y **"página de sumario"** sin fecha solo enseñan el boletín del día: para no perder ninguno, hay que ejecutar el script a diario.

**No se leen (4):** Almería (sistema anti-bots con CAPTCHA), Ciudad Real (certificado TLS incompleto; no se desactiva la verificación), Guadalajara (bloquea la IP) y Melilla (los enlaces de su feed están rotos). El detalle está en `NO_LEIDOS`, en [`fuentes_bop.py`](fuentes_bop.py).

Con las palabras del ejemplo, una ejecución de 3 días tarda unos 2-3 minutos. Casi todo ese tiempo se va en abrir los PDF de los anuncios de empleo que no dicen de qué plaza son (sobre todo Córdoba y Jaén) y los boletines completos.

### Añadir un boletín

Si un boletín tiene una página con la lista de anuncios de cada día, normalmente basta con añadir una entrada en `fuentes_bop.py` con la URL y unos selectores CSS. Por ejemplo, Toledo:

```python
{
    "provincia": "Toledo",
    "boletin": "BOP Toledo",
    "tipo": "html",
    "url": "https://bop.diputoledo.es/webEbop/ebopResumen.jsp?publication_date={0:%d/%m/%Y}&publication_date_to={0:%d/%m/%Y}",
    "item": "div.announce",                              # cada anuncio
    "titulo": "li:-soup-contains('Resumen/Asunto')",     # dónde está el título
    "enlace": "a[href^=DocGet]",                         # enlace al PDF
},
```

## Limitaciones

- Las webs de los boletines cambian: si un portal se rediseña, su entrada en `fuentes_bop.py` dejará de funcionar y aparecerá al final del informe como "no se pudo leer" o con 0 anuncios.
- Si activas Galicia o el País Vasco (`EXCLUIR_COMUNIDADES`), ten en cuenta que varios de sus boletines publican en gallego o euskera. El ejemplo ya incluye "bombeiro", "emerxencias" y "suhiltzaile".
- En los boletines leídos como PDF completo o página de sumario (Valencia, Alicante, Segovia, Ceuta, Palencia, BOIB, Cádiz, Zaragoza…), el resultado enlaza al boletín entero, no al anuncio concreto.
- Ceuta: si un mismo día sale un boletín ordinario y uno extraordinario, solo se lee el primero de la lista.
- Alicante: el nº de boletín se estima por los días laborables del año y se comprueba; si algún año hay muchos más festivos de lo normal, habría que ajustar la estimación en `buscador/bop.py`.
- Málaga: los anuncios están tras Cloudflare, así que solo se busca en su resumen de la portada (los enlaces sí funcionan en el navegador).
- Algunos boletines solo publican PDF escaneados. Sin texto, no se puede buscar dentro.
- El BOE solo publica un extracto de las convocatorias locales; las bases completas están en el BOP o en el boletín autonómico. Comprueba siempre plazos y requisitos en el boletín original.
- Los feeds de los BOP solo muestran los últimos anuncios. Si revisas muchos días hacia atrás, en los boletines con mucho volumen pueden faltar los más antiguos.
