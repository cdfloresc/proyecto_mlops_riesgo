#!/usr/bin/env python3
"""
Módulo de Entrenamiento y Optimización de Modelos de Machine Learning.
Carga el conjunto de datos procesados, excluye variables que causan fuga de datos (GPA),
entrena un RandomForestClassifier optimizado por GridSearchCV y evalúa su desempeño con métricas robustas.
Finalmente, serializa el mejor estimador obtenido en un archivo .joblib.
"""

import os
import logging
from typing import Tuple, Dict, Any
import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, accuracy_score, f1_score

# Configuración de logs profesional
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_processed_data(file_path: str) -> pd.DataFrame:
    """
    Carga el dataset procesado de estudiantes.
    """
    if not os.path.exists(file_path):
        logger.error(f"El archivo de datos procesados no existe en: {file_path}")
        raise FileNotFoundError(f"No se encontró el archivo: {file_path}")
    
    df = pd.read_csv(file_path)
    logger.info(f"Dataset procesado cargado exitosamente. Dimensiones: {df.shape}")
    return df


def split_features_target(df: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Separa las características (X) y la variable objetivo (y).
    Excluye explícitamente las columnas que representan fuga de datos o identificadores no predictivos.
    
    Filtros aplicados:
    - 'RiskLevel': Variable objetivo.
    - 'GPA': Excluida para evitar Fuga de Datos (Data Leakage) ya que correlaciona directamente con la nota.
    - 'StudentID': Excluida por ser un identificador irrelevante para el aprendizaje.
    """
    columns_to_exclude = ["RiskLevel", "GPA", "StudentID"]
    
    # Validaciones previas
    for col in ["RiskLevel", "GPA"]:
        if col not in df.columns:
            logger.warning(f"La columna esperada '{col}' no se encuentra en el DataFrame.")
            
    # Separación
    X = df.drop(columns=[col for col in columns_to_exclude if col in df.columns])
    y = df["RiskLevel"]
    
    logger.info(f"Características separadas. Dimensiones de X: {X.shape}, Variables predictoras: {list(X.columns)}")
    return X, y


def build_pipeline() -> Pipeline:
    """
    Construye el pipeline de procesamiento y modelado.
    Aunque RandomForest no requiere estrictamente escalado de variables,
    se incluye un StandardScaler en el pipeline para asegurar consistencia
    arquitectural ante futuros cambios de algoritmo (ej. SVM, Regresión Logística).
    """
    pipeline = Pipeline([
        ("scaler", StandardScaler()),
        ("classifier", RandomForestClassifier(
            class_weight="balanced", 
            random_state=42, 
            n_jobs=-1
        ))
    ])
    return pipeline


def optimize_hyperparameters(X_train: pd.DataFrame, y_train: pd.Series, pipeline: Pipeline) -> GridSearchCV:
    """
    Realiza la búsqueda de hiperparámetros óptimos mediante validación cruzada y rejilla.
    Optimiza con base en la métrica F1-Score Macro debido al desbalance de clases.
    """
    # Definición de la grilla de hiperparámetros para el clasificador dentro del pipeline
    param_grid = {
        "classifier__n_estimators": [50, 100, 200],
        "classifier__max_depth": [5, 8, 12, None],
        "classifier__min_samples_split": [2, 5, 10],
        "classifier__min_samples_leaf": [1, 2, 4]
    }
    
    logger.info("Iniciando búsqueda de hiperparámetros con GridSearchCV (cv=5)...")
    
    # GridSearchCV optimizando f1_macro
    grid_search = GridSearchCV(
        estimator=pipeline,
        param_grid=param_grid,
        cv=5,
        scoring="f1_macro",
        n_jobs=-1,
        verbose=1
    )
    
    grid_search.fit(X_train, y_train)
    
    logger.info(f"Búsqueda finalizada. Mejores hiperparámetros: {grid_search.best_params_}")
    logger.info(f"Mejor puntuación F1 Macro (CV): {grid_search.best_score_:.4f}")
    
    return grid_search


def evaluate_model(model: Any, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
    """
    Evalúa el rendimiento del modelo en el conjunto de pruebas e imprime métricas.
    """
    y_pred = model.predict(X_test)
    
    acc = accuracy_score(y_test, y_pred)
    f1_macro = f1_score(y_test, y_pred, average="macro")
    report = classification_report(
        y_test, 
        y_pred, 
        target_names=["Riesgo Bajo (0)", "Riesgo Moderado (1)", "Riesgo Alto (2)"]
    )
    
    print("\n" + "="*50)
    print("MÉTRICAS DE EVALUACIÓN DEL MODELO (TEST SET)")
    print("="*50)
    print(f"Accuracy de Prueba  : {acc:.4f}")
    print(f"F1-Score Macro      : {f1_macro:.4f}")
    print("\nReporte de Clasificación Detallado:")
    print(report)
    print("="*50 + "\n")
    
    return {
        "accuracy": acc,
        "f1_macro": f1_macro,
        "classification_report": report
    }


def save_model(model: Any, output_path: str) -> None:
    """
    Guarda el modelo serializado en formato .joblib.
    """
    try:
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            logger.info(f"Directorio de modelos creado: {output_dir}")
            
        joblib.dump(model, output_path)
        logger.info(f"Modelo exportado con éxito en: {output_path}")
    except Exception as e:
        logger.error(f"Error al serializar el modelo: {str(e)}")
        raise e


def main() -> None:
    # Definición de rutas relativas
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "students_processed.csv")
    model_output_path = os.path.join(base_dir, "models", "risk_model_v1.joblib")
    
    logger.info("Iniciando Fase 2: Entrenamiento y Optimización...")
    
    try:
        # 1. Cargar datos
        df = load_processed_data(data_path)
        
        # 2. Separar predictoras y objetivo
        X, y = split_features_target(df)
        
        # 3. División Train/Test (80% / 20%) con estratificación para conservar balance
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, 
            test_size=0.20, 
            random_state=42, 
            stratify=y
        )
        logger.info(f"Partición de datos lista. Train: {X_train.shape[0]} reg, Test: {X_test.shape[0]} reg.")
        
        # 4. Construir Pipeline
        pipeline = build_pipeline()
        
        # 5. Optimización con GridSearchCV
        grid_search = optimize_hyperparameters(X_train, y_train, pipeline)
        
        # 6. Evaluar el mejor estimador
        best_model = grid_search.best_estimator_
        evaluate_model(best_model, X_test, y_test)
        
        # 7. Serializar el mejor modelo
        save_model(best_model, model_output_path)
        
        logger.info("Proceso de modelado y serialización finalizado con éxito.")
        
    except Exception as e:
        logger.critical(f"El proceso de entrenamiento falló debido a: {str(e)}")


if __name__ == "__main__":
    main()
