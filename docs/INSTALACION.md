# Instalación y uso

[← Volver al README](../README.md)

Hay dos formas de usarlo. **Con Python** es la más sencilla, también si no sabes programar. **Con Docker** es una alternativa si ya lo tienes instalado.

## Con Python (recomendado)

### Windows, paso a paso

1. **Instala Python.** Descárgalo de [python.org/downloads](https://www.python.org/downloads/), versión 3.10 o superior. En la primera pantalla del instalador, **marca la casilla "Add python.exe to PATH"** y pulsa *Install Now*.
2. **Descarga el proyecto.** En la página del repositorio en GitHub, pulsa **Code → Download ZIP** y descomprímelo donde quieras, por ejemplo en *Documentos*. Si el repositorio es privado, su dueño tiene que darte acceso antes.
3. **Haz doble clic en `ejecutar.bat`.** Se abre una ventana negra:
   - La primera vez dice *"Preparando el entorno por primera vez"* y tarda un par de minutos, porque instala lo que necesita.
   - Después busca en los boletines, que tarda unos minutos, y **abre el informe en el navegador**.
4. Para las siguientes veces, solo el paso 3.

Si Windows muestra un aviso de *"Windows protegió su PC"*, pulsa *Más información → Ejecutar de todas formas*. Aparece porque `ejecutar.bat` es un archivo descargado de internet.

**Si sale "No se ha encontrado Python",** reinstala Python marcando la casilla del paso 1, o reinicia el ordenador.

**Si algo falla,** la ventana no se cierra sola. Copia el mensaje y pásaselo a quien te ayude o a una IA.

### macOS y Linux

Con Python 3.10 o superior instalado, desde la carpeta del proyecto:

```bash
./ejecutar.sh
```

### Desde la terminal (cualquier sistema)

`ejecutar.bat` y `ejecutar.sh` hacen esto, dentro de un entorno propio del proyecto (la carpeta `.venv`):

```bash
pip install -r requirements.txt
python main.py --abrir
```

Los datos se guardan solos en las carpetas `data/` e `informes/` del proyecto.

## Opciones

Se añaden detrás del comando: `ejecutar.bat --dias 7`, `./ejecutar.sh --dias 7` o `python main.py --dias 7`.

| Opción | Qué hace |
|---|---|
| `--dias N` | Revisa los últimos N días (por defecto, `DIAS` de `config.py`) |
| `--hasta AAAA-MM-DD` | Último día del periodo (por defecto, hoy) |
| `--solo-boe` | Solo el BOE, sin boletines provinciales |
| `--solo-bop` | Solo los boletines provinciales |
| `--todo` | Incluye lo ya avisado (ignora `data/vistos.json`) |
| `--sin-ocultar` | No oculta nada (ignora `OCULTAR_SISTEMAS`) |
| `--no-guardar` | No guarda nada en `data/`: útil para hacer pruebas |
| `--abrir` | Abre el informe en el navegador al terminar (`ejecutar.bat` lo hace siempre) |
| `-v`, `--verbose` | Muestra más detalle de lo que va haciendo |

Ejemplos:

```bash
python main.py --dias 7                      # ponerse al día con la última semana
python main.py --hasta 2026-11-27 --dias 5   # un periodo concreto
python main.py --solo-boe --no-guardar       # prueba rápida, sin tocar data/
```

## Cambiar la configuración

Abre `config.py` con el **Bloc de notas** (clic derecho → *Abrir con*) y cambia lo que necesites: palabras, provincias, temario… Los cambios se aplican la siguiente vez que lo ejecutes. Todas las opciones están en la [guía de configuración](CONFIGURACION.md).

Respeta las comillas y las comas de cada línea: si falta una, el script no arranca y el mensaje de error dice en qué línea está el problema.

## Cuánto tarda

Una ejecución de 3 días tarda unos **2-3 minutos**. La mayor parte se va en abrir los PDF de los anuncios de empleo con título genérico. Cada boletín tiene un límite de 4 minutos para abrir textos: si su servidor va lento, el script avisa y sigue con lo que tiene.

## Ejecutarlo cada día

Conviene ejecutarlo **a diario** (de lunes a sábado), porque algunos boletines solo muestran el último número. Si un día no se ejecuta, la siguiente ejecución recupera los días anteriores dentro de `DIAS`, salvo en esos boletines.

### Windows (Programador de tareas)

Ejecuta antes `ejecutar.bat` al menos una vez, para que se cree la carpeta `.venv`.

1. Abre el **Programador de tareas** y elige **Crear tarea básica**.
2. Desencadenador: **Diariamente**, a las 9:00.
3. Acción: **Iniciar un programa**:
   - **Programa:** `<carpeta-del-proyecto>\.venv\Scripts\python.exe`
   - **Argumentos:** `main.py`
   - **Iniciar en:** `<carpeta-del-proyecto>`

El informe de cada día queda en la carpeta `informes`. Si quieres que se abra solo, añade `--abrir` a los argumentos.

### macOS y Linux (cron)

```bash
0 9 * * 1-6 cd <carpeta-del-proyecto> && .venv/bin/python main.py
```

## Con Docker (alternativa)

Si ya usas [Docker](https://www.docker.com/), desde la carpeta del proyecto:

```bash
docker build -t boe-scrapper .
docker run --rm -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

En PowerShell, cambia `$PWD` por `${PWD}`. Los volúmenes son imprescindibles:

| Volumen | Por qué |
|---|---|
| `informes/` | Ahí quedan los informes. Sin él, se pierden al acabar. |
| `data/` | Guarda lo ya avisado, el seguimiento y el temario. Sin él, cada ejecución empieza de cero. |

La imagen lleva copiado `config.py`. Si lo cambias, reconstruye la imagen con `docker build -t boe-scrapper .` o móntalo al ejecutar:

```bash
docker run --rm -v "$PWD/config.py:/app/config.py" -v "$PWD/informes:/app/informes" -v "$PWD/data:/app/data" boe-scrapper
```

## Empezar de cero

Para olvidar el historial, borra el archivo correspondiente de `data/`:

| Archivo | Qué se reinicia |
|---|---|
| `data/vistos.json` | Lo ya avisado: volverán a salir resultados antiguos |
| `data/convocatorias.json` | El seguimiento de convocatorias |
| `data/temario.json` | El estado del temario: la siguiente ejecución lo vuelve a tomar como punto de partida |
