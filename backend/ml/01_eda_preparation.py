#!/usr/bin/env python3
"""
Módulo de Análisis Exploratorio de Datos (EDA) y Preparación de Datos.
Este script carga el conjunto de datos de rendimiento estudiantil, realiza transformaciones
de la variable objetivo para definir el Nivel de Riesgo Académico, genera un reporte estadístico
e interactivo básico en la consola y guarda el dataset procesado.
"""

import os
import logging
from typing import Tuple
import pandas as pd
import numpy as np

# Configuración de logs con formato profesional
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


def load_dataset(file_path: str) -> pd.DataFrame:
    """
    Carga el conjunto de datos desde un archivo CSV.

    Args:
        file_path (str): Ruta al archivo CSV.

    Returns:
        pd.DataFrame: DataFrame cargado.

    Raises:
        FileNotFoundError: Si el archivo no existe en la ruta proporcionada.
        pd.errors.EmptyDataError: Si el archivo está vacío.
    """
    if not os.path.exists(file_path):
        logger.error(f"El archivo no existe en la ruta: {file_path}")
        raise FileNotFoundError(f"Archivo no encontrado: {file_path}")
    
    try:
        df = pd.read_csv(file_path)
        logger.info(f"Dataset cargado correctamente. Dimensiones: {df.shape}")
        return df
    except pd.errors.EmptyDataError as e:
        logger.error("El archivo CSV está vacío.")
        raise e
    except Exception as e:
        logger.error(f"Error inesperado al cargar el archivo: {str(e)}")
        raise e


def transform_target_variable(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transforma la variable objetivo 'GradeClass' a una nueva variable 'RiskLevel'.
    
    Mapeo:
    - 0 y 1 -> Riesgo Bajo (0)
    - 2 -> Riesgo Moderado (1)
    - 3 y 4 -> Riesgo Alto (2)

    Args:
        df (pd.DataFrame): DataFrame original.

    Returns:
        pd.DataFrame: DataFrame modificado con la columna 'RiskLevel' y sin 'GradeClass'.
    """
    if "GradeClass" not in df.columns:
        logger.error("La columna 'GradeClass' no se encuentra en el DataFrame.")
        raise KeyError("Columna 'GradeClass' requerida para la transformación.")

    df_copy = df.copy()
    
    # Definición de las condiciones de mapeo
    conditions = [
        df_copy["GradeClass"].isin([0.0, 1.0]),
        df_copy["GradeClass"].isin([2.0]),
        df_copy["GradeClass"].isin([3.0, 4.0])
    ]
    # Valores numéricos asignados a cada nivel de riesgo
    # 0 = Riesgo Bajo, 1 = Riesgo Moderado, 2 = Riesgo Alto
    choices = [0, 1, 2]
    
    df_copy["RiskLevel"] = np.select(conditions, choices, default=np.nan)
    
    # Validar que no queden valores nulos en el nuevo target (por si GradeClass tiene valores fuera de 0-4)
    if df_copy["RiskLevel"].isnull().any():
        n_nulos = df_copy["RiskLevel"].isnull().sum()
        logger.warning(f"Se detectaron {n_nulos} valores nulos o fuera de rango en la variable RiskLevel tras el mapeo. Se eliminarán.")
        df_copy = df_copy.dropna(subset=["RiskLevel"])
        
    df_copy["RiskLevel"] = df_copy["RiskLevel"].astype(int)
    
    # Eliminamos la columna original para evitar duplicidad de variables objetivo
    df_copy = df_copy.drop(columns=["GradeClass"])
    
    logger.info("Transformación de 'GradeClass' a 'RiskLevel' realizada exitosamente.")
    return df_copy


def generate_statistics_report(df: pd.DataFrame) -> None:
    """
    Imprime en consola un reporte estadístico básico del DataFrame.

    Args:
        df (pd.DataFrame): DataFrame a analizar.
    """
    print("\n" + "="*50)
    print("REPORTE ESTADÍSTICO BÁSICO Y CALIDAD DE DATOS")
    print("="*50)
    
    # 1. Información General
    print(f"\n--- INFORMACIÓN GENERAL ---")
    print(f"Total de Registros (Estudiantes): {df.shape[0]}")
    print(f"Total de Variables: {df.shape[1]}")
    
    # 2. Análisis de Nulos
    print(f"\n--- ANÁLISIS DE VALORES NULOS ---")
    nulos = df.isnull().sum()
    if nulos.sum() == 0:
        print("No se detectaron valores nulos en el dataset. ¡Calidad de datos óptima!")
    else:
        print(nulos[nulos > 0])
        
    # 3. Distribución de la variable objetivo 'RiskLevel'
    if "RiskLevel" in df.columns:
        print(f"\n--- DISTRIBUCIÓN DE VARIABLE OBJETIVO (RiskLevel) ---")
        dist = df["RiskLevel"].value_counts().sort_index()
        pct = df["RiskLevel"].value_counts(normalize=True).sort_index() * 100
        mapping_labels = {0: "Riesgo Bajo", 1: "Riesgo Moderado", 2: "Riesgo Alto"}
        for val, cnt in dist.items():
            print(f"Clase {val} ({mapping_labels[val]}): {cnt} estudiantes ({pct[val]:.2f}%)")
            
    # 4. Análisis de Correlaciones
    print(f"\n--- CORRELACIÓN CON LAS VARIABLES (Orden descendente absoluto con GPA y RiskLevel) ---")
    # Excluimos ID de estudiante para la correlación
    cols_correlacion = [col for col in df.columns if col not in ["StudentID"]]
    corr_matrix = df[cols_correlacion].corr()
    
    if "GPA" in corr_matrix.columns:
        print("\nTop correlaciones con el GPA (Desempeño Académico Real):")
        gpa_corr = corr_matrix["GPA"].drop("GPA").sort_values(ascending=False)
        for col, val in gpa_corr.items():
            print(f"  - {col:<20}: {val:.4f}")
            
    if "RiskLevel" in corr_matrix.columns:
        print("\nTop correlaciones con la variable objetivo RiskLevel (0=Bajo, 1=Moderado, 2=Alto):")
        risk_corr = corr_matrix["RiskLevel"].drop("RiskLevel").sort_values(ascending=False)
        for col, val in risk_corr.items():
            print(f"  - {col:<20}: {val:.4f}")

    print("="*50 + "\n")


def save_processed_data(df: pd.DataFrame, output_path: str) -> None:
    """
    Guarda el DataFrame procesado en formato CSV.

    Args:
        df (pd.DataFrame): DataFrame procesado.
        output_path (str): Ruta completa de salida.
    """
    try:
        # Asegurar que el directorio de salida existe
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            logger.info(f"Directorio creado: {output_dir}")
            
        df.to_csv(output_path, index=False)
        logger.info(f"Dataset procesado guardado exitosamente en: {output_path}")
    except Exception as e:
        logger.error(f"Error al guardar el dataset procesado: {str(e)}")
        raise e


def main() -> None:
    # Rutas relativas basadas en la estructura del proyecto
    base_dir = os.path.dirname(os.path.abspath(__file__))
    input_file = os.path.join(base_dir, "data", "Student_performance_data _.csv")
    output_file = os.path.join(base_dir, "data", "students_processed.csv")
    
    logger.info("Iniciando la Fase 1: EDA y Preparación de Datos...")
    
    try:
        # 1. Cargar Dataset
        df = load_dataset(input_file)
        
        # 2. Transformar variable objetivo
        df_processed = transform_target_variable(df)
        
        # 3. Generar Reporte Estadístico
        generate_statistics_report(df_processed)
        
        # 4. Guardar dataset procesado
        save_processed_data(df_processed, output_file)
        
        logger.info("Fase 1 completada con éxito.")
        
    except Exception as e:
        logger.critical(f"La preparación de datos falló: {str(e)}")


if __name__ == "__main__":
    main()
