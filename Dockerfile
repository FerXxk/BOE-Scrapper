FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Europe/Madrid

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# informes/ y data/ conviene montarlos como volúmenes para conservarlos:
#   docker run --rm -v "%cd%/informes:/app/informes" -v "%cd%/data:/app/data" boe-bomberos
ENTRYPOINT ["python", "main.py"]
