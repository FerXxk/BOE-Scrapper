# boe-bomberos

Busca cada día en el **BOE** y en los **boletines provinciales (BOP)** todo lo relacionado con bomberos (oposiciones, bolsas, normativa, consorcios…) y genera un informe HTML con enlaces. Opcionalmente lo envía por correo.

## Cómo funciona

- **BOE**: usa la [API de datos abiertos](https://www.boe.es/datosabiertos/) (sumario diario, sin clave). Filtra por palabras clave en el título. En *II.B Oposiciones y concursos* los anuncios de ayuntamientos y diputaciones tienen títulos genéricos ("…para proveer varias plazas"), así que abre su texto completo y busca "bombero" dentro.
- **BOP**: lee los feeds RSS/Atom de los boletines listados en `fuentes_bop.py`. Si el título no basta y el anuncio parece de empleo público, abre la página o el PDF y busca en el texto.
- Guarda lo ya avisado en `data/vistos.json` para no repetir.
- La búsqueda no distingue mayúsculas ni tildes.

## Configuración

Todo está en [`config.py`](config.py):

| Opción | Para qué |
|---|---|
| `DIAS` | Cuántos días hacia atrás revisar |
| `PALABRAS_TITULO` | Palabras que se buscan en títulos y resúmenes |
| `PALABRAS_TEXTO` | Palabras que se buscan en el texto completo de anuncios con título genérico |
| `EXCLUIR` | Palabras que descartan un resultado (p. ej. contratos de suministro) |
| `SECCIONES_BOE` | Secciones del BOE a revisar |
| `PROVINCIAS` | Limitar los BOP a ciertas provincias (vacío = todas) |
| `BOP_LEER_TEXTO` | Abrir el texto de los anuncios de BOP (más completo, más lento) |
| `ENVIAR_CORREO` | Enviar el informe por SMTP (credenciales en `.env`) |

Para añadir o desactivar un boletín, edita `fuentes_bop.py` (`"activo": False`).

## Uso con Docker

```bash
docker build -t boe-bomberos .
docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-bomberos
```

En PowerShell cambia `$PWD` por `${PWD}`. Opciones útiles:

```bash
docker run --rm boe-bomberos --dias 7          # última semana
docker run --rm boe-bomberos --solo-boe        # sin BOP
docker run --rm boe-bomberos --todo            # ignorar lo ya avisado
docker run --rm --env-file .env boe-bomberos --correo   # enviar por correo
```

Si cambias `config.py`, vuelve a hacer `docker build`, o monta el archivo:
`-v "$PWD/config.py:/app/config.py"`.

## Uso sin Docker

```bash
pip install -r requirements.txt
python main.py --dias 3
```

## Programarlo cada mañana

- **Windows**: Programador de tareas → acción `docker run --rm -v ...` a las 9:00, de lunes a sábado.
- **Linux/servidor**: `cron` con `0 9 * * 1-6 docker run --rm ... boe-bomberos --correo`.
- **GitHub Actions**: un workflow con `schedule` que ejecute `python main.py --correo` usando los secretos SMTP.

## Limitaciones

- No todos los BOP tienen RSS o API; los que no tienen no se pueden leer (ver `fuentes_bop.py`).
- Algunos boletines publican solo PDF escaneado: sin texto no se puede buscar dentro.
- Las bases completas de las plazas locales están en el BOP o boletín autonómico; el BOE solo publica el anuncio de apertura de plazo.
