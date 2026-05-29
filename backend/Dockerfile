# =====================================================================
# DOCKERFILE - API Y ML PIPELINE (BACKEND)
# Proyecto: Sistema de Predicción de Riesgo Académico Estudiantil
# Calidad: Empresarial / MLOps en Producción
# =====================================================================

# 1. Imagen base oficial optimizada y ligera
FROM python:3.10-slim

# 2. Configuración de variables de entorno de Python
# PYTHONUNBUFFERED=1: Asegura que los logs de salida estándar se impriman al instante
# PYTHONDONTWRITEBYTECODE=1: Evita que python escriba archivos .pyc en disco
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# 3. Directorio de trabajo del contenedor
WORKDIR /app

# 4. Instalación de dependencias del sistema operativo Debian
# gcc y libpq-dev son requeridos para compilar y enlazar el driver psycopg2 (PostgreSQL)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# 5. Copia e instalación de dependencias de Python utilizando caché de capas
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 6. Copia del código fuente del backend
COPY . /app

# 7. Exposición del puerto donde correrá FastAPI
EXPOSE 8000

# 8. Comando de arranque del contenedor
# Llama primero al script de automatización de base de datos (con lógica de retry) 
# y seguidamente levanta el servidor uvicorn para producción.
CMD ["sh", "-c", "python init_db.py && uvicorn main:app --host 0.0.0.0 --port 8000"]
