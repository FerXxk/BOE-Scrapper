#!/bin/sh
# BOE-Scrapper: busca y abre el informe (macOS y Linux).
# La primera vez prepara el entorno. Opciones extra, por ejemplo:  ./ejecutar.sh --dias 7
set -e
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
    echo "No se ha encontrado Python 3. Instálalo desde https://www.python.org/downloads/"
    exit 1
fi

if [ ! -x .venv/bin/python ]; then
    echo "Preparando el entorno por primera vez, espera un poco..."
    python3 -m venv .venv
fi
echo "Comprobando dependencias..."
.venv/bin/python -m pip install --disable-pip-version-check -q -r requirements.txt

echo
.venv/bin/python main.py --abrir "$@"
