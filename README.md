# BOE-Scrapper

[![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](docs/INSTALACION.md)
[![Windows](https://img.shields.io/badge/Windows-doble%20clic-0078D4)](docs/INSTALACION.md)
[![Boletines](https://img.shields.io/badge/boletines-BOE%20%2B%2037%20BOP-b3261e)](docs/BOLETINES.md)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-green)](LICENSE)

Alertas diarias del BOE y de los boletines provinciales para quien prepara oposiciones: qué ha salido, en qué fase está cada proceso y hasta cuándo puedes presentarte.

<p align="center">
  <img src="docs/img/informe.jpg" alt="Informe del día: cambios en el temario, plazos de solicitud abiertos y seguimiento de convocatorias" width="760">
</p>
<p align="center"><i>Informe real del 23 al 27 de noviembre de 2026, con la configuración del repositorio (oposiciones de bombero).</i></p>

## Lo más destacado

- Revisa el **BOE** y **37 boletines provinciales** cada día, con un lector distinto para cada web: RSS, APIs internas, páginas HTML o PDF.
- **Busca dentro del texto** de los anuncios con título genérico, que es donde las alertas del BOE no llegan.
- Clasifica cada resultado por **fase del proceso**: plazo abierto, bases, admitidos, examen, resultados…
- Calcula la **fecha límite de solicitud** y detecta la **fecha de examen**.
- **Oculta** la promoción interna, la libre designación y los traslados, que no sirven a quien se presenta desde fuera.
- **Sigue cada convocatoria** de las bases al nombramiento y te dice el siguiente paso esperado.
- **Avisa si cambia una ley de tu temario** o si está derogada.
- Sin IA ni claves de API: solo fuentes públicas y reglas sobre el texto.
- Configurado para bomberos, pero vale para **cualquier tema** cambiando las palabras de `config.py`.

## Instalación

No hace falta saber programar.

1. Instala [Python](https://www.python.org/downloads/). En Windows, en la primera pantalla del instalador, marca **"Add python.exe to PATH"**.
2. Descarga el proyecto (en GitHub: **Code → Download ZIP**) y descomprímelo.
3. Haz **doble clic en `ejecutar.bat`**. En Mac o Linux, ejecuta `./ejecutar.sh`.

La primera vez tarda un par de minutos en prepararse. Después busca y **abre el informe en el navegador**. Los informes quedan en la carpeta `informes/`.

Si prefieres la terminal:

```bash
pip install -r requirements.txt
python main.py --abrir
```

También se puede usar con Docker. Todas las opciones y cómo programarlo cada día están en la [guía de instalación](docs/INSTALACION.md).

## Funciones

### Buscar en el BOE y en los boletines provinciales

Las convocatorias locales salen en el BOE con títulos genéricos, y sus bases completas están en el boletín de la provincia. El script lee los dos y abre el texto cuando el título no basta.

```console
$ python main.py --hasta 2026-11-27 --dias 5 --solo-boe
BOE 24/11/2026: 78 disposiciones revisadas, 3 coincidencias.
BOE 25/11/2026: 61 disposiciones revisadas, 1 coincidencias.
…
[Plazo de solicitud abierto] [BOE 25/11/2026] Resolución de 18 de noviembre de 2026, de la Diputación
Provincial de Granada, Organismo Autónomo Agencia Provincial de Extinción de Incendios, referente a la c…
    → Bombero/a · 9 plaza(s) · Acceso libre · solicitudes hasta 10/12/2026
```

En esa semana salieron seis convocatorias, y solo una se habría encontrado por el título. Qué boletines se leen y cómo: [docs/BOLETINES.md](docs/BOLETINES.md).

### Fase, plazas y fecha límite

Cada resultado lleva su fase, sus plazas por categoría y sistema de acceso, la fecha límite de solicitud y la fecha de examen si aparece en el texto.

```console
[Plazo de solicitud abierto] [BOE 24/11/2026] … Ayuntamiento de La Oliva (Las Palmas) …
    → 5 Bombero/a-conductor/a (Acceso libre) + 5 Cabo (Promoción interna) + 1 Sargento (Promoción interna)
      · solicitudes hasta 23/12/2026
[Admitidos y excluidos] [BOP Toledo 01/12/2026] … 8 plazas de Bombero-Conductor del Ayuntamiento de Toledo …
    → Bombero/a-conductor/a · 8 plaza(s) · Acceso libre · examen 12/12/2026
```

Lo que no sirve a quien se presenta desde fuera, como la promoción interna, va plegado al final del informe. Más detalles en [docs/OPOSITORES.md](docs/OPOSITORES.md).

### Seguimiento de cada convocatoria

Los anuncios del mismo organismo y categoría se juntan en una línea de tiempo que se guarda entre ejecuciones, aunque salgan en boletines distintos.

```console
Concello de Santiago de Compostela — Bombero/a-conductor/a
  02/11  Bases / convocatoria          (BOP A Coruña)
  24/11  Plazo de solicitud abierto    (BOE)  → solicitudes hasta el 23/12
  20/01  Admitidos y excluidos         (BOP A Coruña)
  Siguiente paso esperado: lista definitiva de admitidos / fecha del examen
```

_Ejemplo de la prueba del seguimiento, con anuncios simulados._ Todas las convocatorias en seguimiento están en `informes/convocatorias.html`. Ver [docs/OPOSITORES.md](docs/OPOSITORES.md#seguimiento-de-cada-convocatoria).

### Cambios en el temario

Pon en `config.py` las leyes de tu temario. El script avisa cuando el BOE publica una norma que las modifica, con el artículo afectado y el enlace al texto vigente, y también si alguna está derogada.

```console
[Cambio en el temario] RD 2267/2004, seguridad contra incendios en establecimientos industriales:
    Esta norma está DEROGADA. Última referencia: SE DEROGA, con efectos desde el 10 de mayo de 2025,
    por Real Decreto 164/2025, de 4 de marzo (legislación consolidada)
```

El estado de cada ley está en `informes/temario.html`. Ver [docs/OPOSITORES.md](docs/OPOSITORES.md#aviso-de-cambios-en-el-temario).

## Cómo funciona

```mermaid
flowchart TD
    BOE["BOE<br/>API de datos abiertos"] --> T1
    BOP["37 boletines provinciales<br/>RSS · APIs · HTML · PDF"] --> T1
    T1{"¿Coinciden el título<br/>o el resumen?"} -- sí --> AN
    T1 -- no --> T2{"¿Parece un anuncio<br/>de empleo público?"}
    T2 -- sí --> TX["Abre el texto<br/>(HTML o PDF) y busca"]
    TX -- coincide --> AN
    AN["Análisis<br/>fase · plazas · sistema · plazo · examen"] --> OC["Oculta promoción interna,<br/>libre designación y traslados"]
    OC --> SG["Seguimiento por convocatoria<br/>data/convocatorias.json"]
    LEY["Leyes del temario<br/>BOE del día + legislación consolidada"] --> INF
    SG --> INF[["Informe del día<br/>convocatorias.html · temario.html"]]
```

## Estructura

```text
ejecutar.bat         Doble clic en Windows: prepara el entorno, busca y abre el informe
ejecutar.sh          Lo mismo en macOS y Linux
config.py            Lo que se cambia: palabras, zonas, temario…
fuentes_bop.py       Cada boletín provincial y cómo se lee
main.py              Punto de entrada y opciones
buscador/            Lectura del BOE y los BOP, análisis, seguimiento, temario e informe
docs/                Guías
```

## Documentación

| Guía | Contenido |
|---|---|
| [Instalación y uso](docs/INSTALACION.md) | Docker o Python, opciones de línea de comandos, ejecución diaria |
| [Configuración](docs/CONFIGURACION.md) | Palabras clave, zonas, sistemas ocultos, temario, ejemplos para otros temas |
| [Funciones para opositores](docs/OPOSITORES.md) | Fases, plazos, seguimiento de convocatorias, cambios en el temario |
| [Boletines provinciales](docs/BOLETINES.md) | Qué boletines se leen, cuáles no y cómo añadir uno |

## Preguntas frecuentes

#### ¿Necesito saber programar?

No. Basta con instalar Python y hacer doble clic en `ejecutar.bat`. Para cambiar las palabras o las provincias se edita `config.py` con el Bloc de notas. Si algo falla, el mensaje que sale en la ventana se le puede pasar a una IA para que lo explique.

#### ¿Necesito alguna clave o cuenta?

No. Usa la API de datos abiertos del BOE y las webs públicas de los boletines. No usa IA ni servicios de pago.

#### ¿Sirve para otras oposiciones?

Sí. Cambia `TEMA`, las palabras clave y el `TEMARIO` en `config.py`. En la [guía de configuración](docs/CONFIGURACION.md#ejemplos-para-otros-temas) hay ejemplos.

#### ¿Por qué no lee Galicia ni el País Vasco?

En sus oposiciones se suele exigir o puntuar el gallego o el euskera. Se pueden activar quitándolas de `EXCLUIR_COMUNIDADES`. Los boletines de Cataluña no están incluidos.

#### ¿Cada cuánto hay que ejecutarlo?

Una vez al día, de lunes a sábado. Algunos boletines solo enseñan el último número.

#### ¿Las fechas límite son exactas?

Son aproximadas: descuentan fines de semana y festivos nacionales, pero no los autonómicos ni los locales. Comprueba siempre el boletín original.

#### ¿Qué pasa si la web de un boletín cambia?

Su lector puede dejar de funcionar. El informe indica al final los boletines que no se han podido leer. Cada lector es una entrada en `fuentes_bop.py`.

## Contribuir

Las mejoras son bienvenidas, sobre todo lectores para los boletines que aún no se leen y correcciones cuando una web cambia. Antes de proponer un cambio, pruébalo con:

```bash
python main.py --solo-bop --no-guardar -v
```

## Agradecimientos

Este proyecto se apoya en los [datos abiertos del BOE](https://www.boe.es/datosabiertos/), incluida su API de legislación consolidada, y en las webs públicas de las diputaciones y comunidades autónomas que publican sus boletines.

## Licencia

Publicado bajo la [licencia MIT](LICENSE).
