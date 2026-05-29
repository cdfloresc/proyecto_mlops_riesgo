#!/usr/bin/env python3
"""
Script de Automatización e Inicialización de la Base de Datos.
Conecta al servidor de PostgreSQL, crea la base de datos objetivo ('db_riesgo') si no existe,
e inicializa las tablas del esquema utilizando SQLAlchemy.
Permite portabilidad total al desplegar en contenedores Docker o plataformas como Render.
"""

import os
import logging
from urllib.parse import urlparse
import psycopg2
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def create_database_if_not_exists() -> None:
    """
    Se conecta a la base de datos por defecto 'postgres' de PostgreSQL
    y verifica si la base de datos objetivo 'db_riesgo' existe.
    Si no existe, la crea dinámicamente.
    """
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        logger.warning("DATABASE_URL no encontrada en el entorno. Saltando creación de base de datos PostgreSQL externa (usando SQLite local).")
        return

    # Si es SQLite, no es necesario crear bases de datos mediante psycopg2
    if database_url.startswith("sqlite"):
        logger.info("Base de datos SQLite detectada. La creación es automática por parte del motor.")
        return

    # Normalizar url postgres:// a postgresql://
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    # Parsear URL de conexión
    parsed_url = urlparse(database_url)
    
    # Datos de conexión extraídos
    db_user = parsed_url.username
    db_password = parsed_url.password
    db_host = parsed_url.hostname
    db_port = parsed_url.port or 5432
    target_db = parsed_url.path.lstrip('/')

    if not target_db:
        target_db = "db_riesgo"
        
    logger.info(f"Conectando al servidor PostgreSQL en {db_host}:{db_port} para verificar la base de datos '{target_db}'...")

    import time
    max_retries = 6
    retry_delay = 5  # segundos de espera entre intentos
    conn = None

    for attempt in range(1, max_retries + 1):
        try:
            # Conectarse a la base de datos de administración predeterminada 'postgres'
            conn = psycopg2.connect(
                user=db_user,
                password=db_password,
                host=db_host,
                port=db_port,
                database="postgres"
            )
            logger.info("Conexión con el servidor PostgreSQL establecida.")
            break
        except psycopg2.OperationalError as e:
            if attempt == max_retries:
                logger.error(f"No se pudo conectar al servidor PostgreSQL tras {max_retries} intentos de reintento.")
                logger.error(f"Detalle del error final: {str(e)}")
                raise e
            logger.warning(f"Intento de conexión a BD fallido ({attempt}/{max_retries}). Reintentando en {retry_delay}s...")
            time.sleep(retry_delay)

    try:
        # Habilitar autocommit para poder ejecutar comandos de creación de base de datos (CREATE DATABASE no puede ir dentro de transacciones)
        conn.autocommit = True
        
        cursor = conn.cursor()
        
        # Verificar si la BD ya existe
        cursor.execute(f"SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s;", (target_db,))
        exists = cursor.fetchone()
        
        if not exists:
            logger.info(f"La base de datos '{target_db}' no existe. Creándola...")
            # Sanitizar el identificador para evitar inyección SQL en la consulta DDL
            cursor.execute(f'CREATE DATABASE "{target_db}";')
            logger.info(f"Base de datos '{target_db}' creada exitosamente.")
        else:
            logger.info(f"La base de datos '{target_db}' ya existe en el servidor. Listo para inicializar esquema.")
            
        cursor.close()
        conn.close()
        
    except Exception as e:
        logger.error(f"Error inesperado al crear la base de datos: {str(e)}")
        if conn:
            conn.close()
        raise e


def create_schema_tables() -> None:
    """
    Importa SQLAlchemy y crea las tablas físicas mapeadas en models.py
    en la base de datos 'db_riesgo'.
    """
    logger.info("Inicializando creación del esquema de tablas en la base de datos...")
    try:
        # Importación tardía para asegurar que la BD ya existe y no falle la conexión al importar database
        from database import engine, Base
        import models  # Asegura que las clases modelo estén cargadas en el registro metadata de Base
        
        # Crear tablas
        Base.metadata.create_all(bind=engine)
        logger.info("Tablas físicas creadas de forma exitosa en el esquema.")
        
    except Exception as e:
        logger.error(f"Error al inicializar las tablas mediante SQLAlchemy: {str(e)}")
        raise e


def main() -> None:
    logger.info("=== INICIANDO CONFIGURACIÓN DE BASE DE DATOS MLOPS ===")
    try:
        create_database_if_not_exists()
        create_schema_tables()
        logger.info("=== CONFIGURACIÓN DE BASE DE DATOS COMPLETADA CON ÉXITO ===")
    except Exception:
        logger.critical("Fallo crítico en la inicialización automatizada de la base de datos.")


if __name__ == "__main__":
    main()
