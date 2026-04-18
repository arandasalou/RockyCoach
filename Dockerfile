# Imagen ligera de Python con todo lo que edge-tts y httpx necesitan
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Europe/Madrid

# Dependencias del sistema mínimas (certificados + curl para healthcheck)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cache de dependencias
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copia del código
COPY . .

# Crear directorio para la base de datos persistente (montado por Fly Volume)
RUN mkdir -p /data
ENV DB_PATH=/data/rockycoach.db

# Usuario no-root
RUN useradd --create-home --shell /bin/bash rocky \
    && chown -R rocky:rocky /app /data
USER rocky

# Puerto opcional (solo para callback OAuth de Google Fit)
EXPOSE 8080

# Long polling — sin webhook, sin URL pública necesaria
CMD ["python", "-u", "main.py"]
