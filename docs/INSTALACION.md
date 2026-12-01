# Instalación y uso

[← Volver al README](../README.md)

## Con Docker (recomendado)

Requisitos: [Docker](https://www.docker.com/) y una copia del repositorio.

```bash
git clone <repo-url>
cd BOE-Scrapper
docker build -t boe-scrapper .
```

Para ejecutarlo, montando las carpetas donde se guardan los informes y el estado:

```bash
docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

En PowerShell:

```powershell
docker run --rm -v "${PWD}/informes:/app/informes" -v "${PWD}/data:/app/data" boe-scrapper
```

| Volumen | Por qué es importante |
|---|---|
| `informes/` | Ahí quedan los informes HTML. Sin el volumen, se pierden al acabar. |
| `data/` | Guarda lo ya avisado, el seguimiento de convocatorias y el estado del temario. Sin él, cada ejecución empieza de cero. |

### Después de cambiar `config.py`

La imagen lleva copiado `config.py`, así que tienes dos opciones. La primera es reconstruir la imagen:

```bash
docker build -t boe-scrapper .
```

La segunda es montar tu `config.py` al ejecutar, sin reconstruir:

```bash
docker run --rm -v "$PWD/config.py:/app/config.py" -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

## Sin Docker

Requisitos: Python 3.10 o superior (la imagen usa 3.12).

```bash
pip install -r requirements.txt
python main.py
```

## Opciones de línea de comandos

| Opción | Qué hace |
|---|---|
| `--dias N` | Revisa los últimos N días (por defecto, `DIAS` de `config.py`) |
| `--hasta AAAA-MM-DD` | Último día del periodo (por defecto, hoy) |
| `--solo-boe` | Solo el BOE, sin boletines provinciales |
| `--solo-bop` | Solo los boletines provinciales |
| `--todo` | Incluye lo ya avisado (ignora `data/vistos.json`) |
| `--sin-ocultar` | No oculta nada (ignora `OCULTAR_SISTEMAS`) |
| `--no-guardar` | No guarda nada en `data/`: útil para hacer pruebas |
| `-v`, `--verbose` | Muestra más detalle de lo que va haciendo |

Ejemplos:

```bash
docker run --rm boe-scrapper --dias 7                      # ponerse al día con la última semana
docker run --rm boe-scrapper --hasta 2026-11-27 --dias 5   # un periodo concreto
docker run --rm boe-scrapper --solo-boe --no-guardar       # prueba rápida, sin tocar data/
```

## Cuánto tarda

Con la configuración del repositorio, una ejecución de 3 días tarda unos **2-3 minutos**. La mayor parte se va en abrir los PDF de los anuncios de empleo con título genérico. Cada boletín tiene un límite de 4 minutos para abrir textos: si su servidor va lento, el script avisa y sigue con lo que tiene.

## Ejecutarlo cada día

Hay que ejecutarlo **a diario** (de lunes a sábado), porque algunos boletines solo muestran el último número. Si un día no se ejecuta, la siguiente ejecución recupera los días anteriores dentro de `DIAS`, salvo en esos boletines.

### Windows (Programador de tareas)

1. Abre el **Programador de tareas** y elige **Crear tarea básica**.
2. Desencadenador: **Diariamente**, a las 9:00.
3. Acción: **Iniciar un programa**.
   - Programa: `powershell.exe`
   - Argumentos (cambia la ruta por la de tu carpeta):

```text
-NoProfile -Command "cd '<ruta-del-proyecto>'; docker run --rm -v \"${PWD}/informes:/app/informes\" -v \"${PWD}/data:/app/data\" boe-scrapper"
```

Docker Desktop tiene que estar abierto a esa hora.

### Linux o servidor (cron)

```bash
0 9 * * 1-6 cd <ruta-del-proyecto> && docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

## Empezar de cero

Para olvidar el historial, borra el archivo correspondiente de `data/`:

| Archivo | Qué se reinicia |
|---|---|
| `data/vistos.json` | Lo ya avisado: volverán a salir resultados antiguos |
| `data/convocatorias.json` | El seguimiento de convocatorias |
| `data/temario.json` | El estado del temario: la siguiente ejecución lo vuelve a tomar como punto de partida |
