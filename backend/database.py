import os
import logging
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# Configuración de logs
logger = logging.getLogger(__name__)

# Cargar variables de entorno desde el archivo .env
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    logger.warning("DATABASE_URL no está definida en el entorno. Se usará una base de datos SQLite local por defecto para desarrollo.")
    DATABASE_URL = "sqlite:///./local_development.db"
else:
    # Soporte y corrección para URLs que comienzan con postgres:// (requerido por SQLAlchemy 1.4+)
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Configuración del motor de base de datos
# Si es SQLite, habilitamos connect_args={"check_same_thread": False} para compatibilidad con FastAPI multihilo
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

try:
    engine = create_engine(
        DATABASE_URL,
        connect_args=connect_args,
        pool_pre_ping=True  # Verifica si la conexión sigue viva antes de usarla (evita conexiones caídas)
    )
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base = declarative_base()
    logger.info("Motor de base de datos inicializado exitosamente.")
except Exception as e:
    logger.critical(f"Error crítico al inicializar el motor de base de datos: {str(e)}")
    raise e


# Dependencia para obtener la sesión de base de datos por petición (fastapi request)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
