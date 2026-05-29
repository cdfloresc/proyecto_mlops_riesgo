import os
import sys
import logging
from contextlib import asynccontextmanager
from typing import Dict, Any

# Añadir la carpeta contenedora del script al sys.path para resolver importaciones
# independientemente del directorio de trabajo actual (CWD) de la ejecución.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import pandas as pd
import joblib
from fastapi import FastAPI, Depends, HTTPException, status, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import importlib.util

# Importaciones locales
from database import engine, Base, get_db
from models import PredictionLog
from schemas import StudentInput, PredictionResponse

# Configuración de logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# Diccionario global o estado para almacenar el modelo y evitar recargarlo
ml_models = {}

# Orden estricto de las columnas predictoras tal como se definió en la Fase 2 (excluyendo GPA e ID)
FEATURE_COLS = [
    "Age",
    "Gender",
    "Ethnicity",
    "ParentalEducation",
    "StudyTimeWeekly",
    "Absences",
    "Tutoring",
    "ParentalSupport",
    "Extracurricular",
    "Sports",
    "Music",
    "Volunteering"
]

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manejador del ciclo de vida (Lifespan) de FastAPI.
    Crea las tablas en la base de datos al iniciar y carga el modelo serializado en memoria.
    """
    logger.info("Iniciando servidor de FastAPI...")
    
    # 1. Crear tablas en la base de datos (PostgreSQL/SQLite) si no existen
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("Tablas de base de datos creadas/verificadas exitosamente.")
    except Exception as e:
        logger.error(f"Error al crear tablas en base de datos: {str(e)}")
        # No detenemos el inicio si falla la BD (puede que el host no esté listo aún), pero queda registrado.
        
    # 2. Cargar el modelo .joblib en memoria (caching)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    active_path = os.path.join(base_dir, "ml", "models", "risk_model_active.joblib")
    v1_path = os.path.join(base_dir, "ml", "models", "risk_model_v1.joblib")
    
    # Intenta cargar primero la versión activa reentrenada (active) o cae al modelo base (v1)
    model_path = active_path if os.path.exists(active_path) else v1_path
    
    if not os.path.exists(model_path):
        logger.critical(f"No se encontró ningún archivo de modelo en {active_path} ni {v1_path}. La predicción fallará.")
    else:
        try:
            ml_models["risk_classifier"] = joblib.load(model_path)
            logger.info(f"Modelo cargado exitosamente en memoria desde: {model_path}")
        except Exception as e:
            logger.critical(f"Error al cargar el modelo joblib: {str(e)}")
            
    yield
    
    # Limpieza de recursos al apagar
    ml_models.clear()
    logger.info("Servidor FastAPI apagándose, recursos liberados.")


# Inicialización de FastAPI con el ciclo de vida gestionado por lifespan
app = FastAPI(
    title="API de Predicción de Riesgo Académico Estudiantil",
    description="Servicio web empresarial que clasifica estudiantes según su nivel de riesgo y registra las predicciones en base de datos para monitoreo.",
    version="1.0.0",
    lifespan=lifespan
)

# Configuración de CORS middleware para permitir peticiones del Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Cambiar a dominios específicos en producción (ej. ["http://localhost:3000"])
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", status_code=status.HTTP_200_OK)
def health_check():
    """
    Endpoint de salud para balanceadores de carga o Kubernetes.
    """
    model_loaded = "risk_classifier" in ml_models
    return {
        "status": "healthy" if model_loaded else "degraded",
        "model_loaded": model_loaded,
        "database_connected": True  # En producción se puede testear la conexión a la base de datos
    }


@app.post("/api/v1/predict", response_model=PredictionResponse, status_code=status.HTTP_201_CREATED)
def predict_risk(student_data: StudentInput, db: Session = Depends(get_db)):
    """
    Endpoint principal para realizar la clasificación del nivel de riesgo académico de un estudiante.
    
    Proceso:
    1. Recibe y valida los datos de entrada a través del esquema Pydantic.
    2. Construye un DataFrame respetando el orden exacto de las variables predictoras del entrenamiento.
    3. Ejecuta la inferencia utilizando el pipeline cargado en memoria.
    4. Guarda los datos de entrada y el resultado en la tabla PredictionLogs en PostgreSQL.
    5. Retorna la predicción y etiquetas de negocio al cliente.
    """
    # Validar que el modelo está cargado en memoria
    model = ml_models.get("risk_classifier")
    if model is None:
        logger.error("Se solicitó una predicción pero el modelo no está cargado.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="El clasificador no está cargado en el servidor."
        )

    try:
        # Convertir el objeto Pydantic a diccionario
        input_dict = student_data.model_dump()
        
        # Crear DataFrame en una sola fila asegurando el orden exacto de las columnas de entrenamiento
        input_df = pd.DataFrame([input_dict])[FEATURE_COLS]
        
        # Realizar la predicción numérica (0, 1 o 2)
        prediction_arr = model.predict(input_df)
        prediction_val = int(prediction_arr[0])
        
        # Mapeo de etiqueta legible para el cliente de negocio
        risk_labels = {0: "Riesgo Bajo", 1: "Riesgo Moderado", 2: "Riesgo Alto"}
        risk_label_str = risk_labels.get(prediction_val, "Desconocido")
        
        # 4. Guardar log en base de datos de manera asíncrona/segura
        # Almacenamos el JSON crudo del input del estudiante y la predicción final
        db_log = PredictionLog(
            input_data=input_dict,
            prediction=prediction_val
        )
        db.add(db_log)
        db.commit()
        db.refresh(db_log)
        
        # Retorno de datos estructurado
        return PredictionResponse(
            prediction=prediction_val,
            risk_label=risk_label_str,
            student_details={
                "Absences": student_data.Absences,
                "StudyTimeWeekly": student_data.StudyTimeWeekly,
                "ParentalSupport": student_data.ParentalSupport
            }
        )
        
    except Exception as e:
        logger.error(f"Fallo durante el proceso de inferencia o persistencia: {str(e)}")
        # Hacemos rollback en caso de fallo de BD para evitar transacciones corruptas
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error en la predicción del modelo: {str(e)}"
        )


def execute_background_retrain() -> None:
    """
    Tarea de segundo plano que carga de forma dinámica el módulo de reentrenamiento
    debido a que su nombre inicia con números (03_retrain_pipeline.py).
    Ejecuta el entrenamiento y actualiza la referencia del modelo en caliente en memoria.
    """
    logger.info("Iniciando ejecución de reentrenamiento asíncrono en background...")
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        retrain_script_path = os.path.join(base_dir, "ml", "03_retrain_pipeline.py")
        
        # Carga dinámica del módulo Python con importlib
        spec = importlib.util.spec_from_file_location("retrain_pipeline", retrain_script_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"No se pudo cargar la especificación del módulo en: {retrain_script_path}")
            
        retrain_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(retrain_module)
        
        # Ejecutar el flujo de entrenamiento combinado
        new_model = retrain_module.run_full_retrain()
        
        if new_model is not None:
            # Reemplazo en caliente (Hot Swapping) del clasificador en memoria
            ml_models["risk_classifier"] = new_model
            logger.info("¡Modelo en memoria actualizado exitosamente al nuevo clasificador reentrenado (Zero-Downtime Hot Swap)!")
        else:
            logger.error("El reentrenamiento asíncrono no devolvió un modelo válido. Se mantendrá el modelo anterior en memoria.")
            
    except Exception as e:
        logger.error(f"Error crítico en la tarea de reentrenamiento de fondo: {str(e)}")


@app.post("/api/v1/maintenance/retrain", status_code=status.HTTP_202_ACCEPTED)
def trigger_retrain(background_tasks: BackgroundTasks):
    """
    Endpoint de mantenimiento para gatillar el reentrenamiento del modelo.
    Utiliza BackgroundTasks de FastAPI para procesar el entrenamiento de forma asíncrona,
    respondiendo inmediatamente al cliente para evitar bloqueos por tiempo de espera de red (HTTP Timeout).
    """
    logger.info("Petición de reentrenamiento recibida.")
    # Agregar la tarea asíncrona al pool de hilos de fondo de FastAPI
    background_tasks.add_task(execute_background_retrain)
    
    return {
        "status": "accepted",
        "message": "Proceso de reentrenamiento de modelo MLOps iniciado exitosamente en background."
    }
