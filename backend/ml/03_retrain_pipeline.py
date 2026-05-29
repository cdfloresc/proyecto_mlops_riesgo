#!/usr/bin/env python3
"""
Módulo de Reentrenamiento Automático Continuo (MLOps Continuous Training).
Extrae datos empíricos de logs acumulados en PostgreSQL, los consolida con el dataset histórico,
entrena un nuevo modelo optimizado y maneja la rotación y respaldo de artefactos físicos (.joblib).
"""

import os
import sys
import logging
import shutil
from typing import Tuple, List, Optional
import pandas as pd
import joblib

# Añadir la carpeta contenedora del backend al sys.path para resolver importaciones
# cuando se corre de forma independiente en la terminal.
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if base_dir not in sys.path:
    sys.path.append(base_dir)

from database import SessionLocal
from models import PredictionLog
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier

# Configuración de logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# Definición de columnas de variables predictoras utilizadas en el modelo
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


def fetch_new_logs_from_db() -> pd.DataFrame:
    """
    Se conecta a la base de datos PostgreSQL, consulta todos los registros
    de predicciones en PredictionLog y los formatea como DataFrame de Pandas.
    """
    logger.info("Conectando a la base de datos para extraer logs de predicciones...")
    db = SessionLocal()
    try:
        # Extraer logs
        logs: List[PredictionLog] = db.query(PredictionLog).all()
        logger.info(f"Logs de producción extraídos de la BD: {len(logs)} registros.")
        
        if not logs:
            logger.warning("No se encontraron registros de logs en la base de datos.")
            return pd.DataFrame(columns=FEATURE_COLS + ["RiskLevel"])
            
        # Transformar logs en un DataFrame estructurado
        data_list = []
        for log in logs:
            input_dict = dict(log.input_data)
            # Asignamos la etiqueta objetivo 'RiskLevel' con base en el valor de predicción del log
            input_dict["RiskLevel"] = int(log.prediction)
            data_list.append(input_dict)
            
        df_logs = pd.DataFrame(data_list)
        
        # Filtrar solo por las columnas deseadas para evitar ruido
        available_cols = [col for col in FEATURE_COLS + ["RiskLevel"] if col in df_logs.columns]
        df_logs = df_logs[available_cols]
        
        # Validar y limpiar posibles valores nulos en los logs
        df_logs = df_logs.dropna(subset=["RiskLevel"])
        logger.info(f"DataFrame de logs generado con éxito. Dimensiones: {df_logs.shape}")
        return df_logs
        
    except Exception as e:
        logger.error(f"Fallo al extraer registros de la base de datos: {str(e)}")
        raise e
    finally:
        db.close()


def load_historical_data(file_path: str) -> pd.DataFrame:
    """
    Carga el dataset histórico procesado.
    """
    if not os.path.exists(file_path):
        logger.error(f"El archivo histórico no existe en la ruta: {file_path}")
        raise FileNotFoundError(f"Archivo histórico no encontrado: {file_path}")
        
    df = pd.read_csv(file_path)
    
    # Filtrar solo las variables requeridas para el modelo
    cols_to_keep = [col for col in FEATURE_COLS + ["RiskLevel"] if col in df.columns]
    df = df[cols_to_keep]
    
    logger.info(f"Datos históricos cargados exitosamente. Dimensiones: {df.shape}")
    return df


def retrain_model_pipeline(df_combined: pd.DataFrame) -> Pipeline:
    """
    Entrena un nuevo clasificador RandomForestClassifier sobre el conjunto combinado
    de datos históricos y nuevos registros acumulados en producción.
    """
    logger.info(f"Iniciando entrenamiento del nuevo modelo sobre {df_combined.shape[0]} registros totales...")
    
    X = df_combined[FEATURE_COLS]
    y = df_combined["RiskLevel"].astype(int)
    
    # Pipeline del modelo usando los hiperparámetros óptimos validados en la Fase 2
    new_pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            n_estimators=100,
            max_depth=None,
            min_samples_split=5,
            min_samples_leaf=2,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1
        ))
    ])
    
    # Ajuste
    new_pipeline.fit(X, y)
    logger.info("Entrenamiento del clasificador completado exitosamente.")
    return new_pipeline


def rotate_and_save_artifacts(new_model: Pipeline) -> Tuple[str, str]:
    """
    Guarda el nuevo modelo como risk_model_v2.joblib y realiza una rotación
    de archivos en la carpeta de modelos para establecer el nuevo modelo como activo.
    
    Rotación:
    - Guarda el nuevo en: backend/ml/models/risk_model_v2.joblib
    - Si existe backend/ml/models/risk_model_active.joblib, lo respalda a risk_model_backup.joblib
    - Si no existe, respalda risk_model_v1.joblib a risk_model_v1_backup.joblib
    - Copia el nuevo risk_model_v2.joblib a risk_model_active.joblib (que es la ruta de carga predeterminada).
    """
    models_dir = os.path.join(base_dir, "ml", "models")
    os.makedirs(models_dir, exist_ok=True)
    
    v2_path = os.path.join(models_dir, "risk_model_v2.joblib")
    active_path = os.path.join(models_dir, "risk_model_active.joblib")
    v1_path = os.path.join(models_dir, "risk_model_v1.joblib")
    
    backup_path = os.path.join(models_dir, "risk_model_backup.joblib")
    v1_backup_path = os.path.join(models_dir, "risk_model_v1_backup.joblib")
    
    # 1. Guardar el nuevo modelo v2 en disco
    joblib.dump(new_model, v2_path)
    logger.info(f"Nuevo artefacto del modelo guardado en: {v2_path}")
    
    # 2. Rotación física de archivos
    try:
        if os.path.exists(active_path):
            # Respaldar el activo anterior
            shutil.copy2(active_path, backup_path)
            logger.info(f"Modelo activo anterior respaldado en: {backup_path}")
        elif os.path.exists(v1_path):
            # Respaldar la versión 1 inicial
            shutil.copy2(v1_path, v1_backup_path)
            logger.info(f"Modelo v1 inicial respaldado en: {v1_backup_path}")
            
        # 3. Establecer v2 como el nuevo modelo activo
        shutil.copy2(v2_path, active_path)
        logger.info(f"Nuevo modelo activo establecido en: {active_path}")
        
    except Exception as e:
        logger.error(f"Fallo durante la rotación de archivos del modelo: {str(e)}")
        raise e
        
    return v2_path, active_path


def run_full_retrain() -> Optional[Pipeline]:
    """
    Orquesta todo el flujo de extracción de datos, combinación, reentrenamiento
    y guardado del nuevo artefacto.
    """
    logger.info("=== INICIANDO PIPELINE DE REENTRENAMIENTO CONTINUO (MLOps) ===")
    try:
        # 1. Cargar datos históricos
        hist_data_path = os.path.join(base_dir, "ml", "data", "students_processed.csv")
        df_historic = load_historical_data(hist_data_path)
        
        # 2. Extraer logs de producción desde PostgreSQL
        df_logs = fetch_new_logs_from_db()
        
        # 3. Consolidar datasets (Histórico + Empírico)
        if not df_logs.empty:
            # Asegurar alineación de tipos en columnas numéricas para evitar errores de tipo en scikit-learn
            for col in FEATURE_COLS:
                if col in df_logs.columns:
                    if col == "StudyTimeWeekly":
                        df_logs[col] = df_logs[col].astype(float)
                    else:
                        df_logs[col] = df_logs[col].astype(int)
                        
            df_combined = pd.concat([df_historic, df_logs], ignore_index=True)
            logger.info(f"Datasets consolidados. Total registros: {df_combined.shape[0]} (Históricos: {df_historic.shape[0]}, Nuevos: {df_logs.shape[0]})")
        else:
            logger.warning("No hay logs nuevos en la BD. Reentrenando el modelo únicamente sobre el dataset histórico.")
            df_combined = df_historic
            
        # 4. Entrenar el nuevo clasificador RandomForest
        new_model = retrain_model_pipeline(df_combined)
        
        # 5. Guardar en disco y rotar archivos
        v2_path, active_path = rotate_and_save_artifacts(new_model)
        
        logger.info("=== PIPELINE DE REENTRENAMIENTO CONTINUO FINALIZADO CON ÉXITO ===")
        return new_model
        
    except Exception as e:
        logger.critical(f"El reentrenamiento automático falló debido a: {str(e)}")
        return None


if __name__ == "__main__":
    run_full_retrain()
