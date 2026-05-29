#!/usr/bin/env python3
"""
Módulo de Evaluación Visual y Generación de Métricas de Calidad del Modelo.
Genera de forma autónoma gráficos esenciales para auditoría de MLOps:
1. Matriz de Confusión (Evaluación de clasificación).
2. Importancia de las Características (Feature Importance).
3. Curva de Aprendizaje (Evaluación de Overfitting y Generalización).
"""

import os
import sys
import logging
import pandas as pd
import numpy as np
import joblib

# Configurar Matplotlib para entornos sin servidor (headless) antes de importar pyplot
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split, learning_curve
from sklearn.metrics import confusion_matrix

# Configuración de logs
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

# Definición de variables predictoras utilizadas en el entrenamiento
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


def load_data_and_model() -> tuple:
    """
    Carga el dataset procesado y el modelo entrenado activo (risk_model_active o v1).
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "data", "students_processed.csv")
    
    active_model_path = os.path.join(base_dir, "models", "risk_model_active.joblib")
    v1_model_path = os.path.join(base_dir, "models", "risk_model_v1.joblib")
    
    # Determinar qué modelo cargar
    model_path = active_model_path if os.path.exists(active_model_path) else v1_model_path
    
    if not os.path.exists(data_path):
        raise FileNotFoundError(f"No se encontró el dataset procesado en: {data_path}")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"No se encontró ningún modelo serializado en: {model_path}")
        
    logger.info(f"Cargando dataset de: {data_path}")
    df = pd.read_csv(data_path)
    
    logger.info(f"Cargando modelo de: {model_path}")
    model = joblib.load(model_path)
    
    return df, model


def generate_plots(df: pd.DataFrame, model) -> None:
    """
    Orquesta la generación de las tres gráficas y las guarda en /backend/ml/reports/.
    """
    base_dir = os.path.dirname(os.path.abspath(__file__))
    reports_dir = os.path.join(base_dir, "reports")
    os.makedirs(reports_dir, exist_ok=True)
    
    # Separar predictoras (X) y objetivo (y)
    X = df[FEATURE_COLS]
    y = df["RiskLevel"].astype(int)
    
    # División Train/Test igual al entrenamiento (80% / 20%)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, 
        test_size=0.20, 
        random_state=42, 
        stratify=y
    )
    
    # Configurar estilo de gráficos
    sns.set_theme(style="darkgrid")
    plt.rcParams.update({'font.size': 10, 'figure.titlesize': 12})
    
    # -----------------------------------------------------------------
    # GRAFICO A: MATRIZ DE CONFUSIÓN
    # -----------------------------------------------------------------
    logger.info("Generando gráfico de Matriz de Confusión...")
    y_pred = model.predict(X_test)
    cm = confusion_matrix(y_test, y_pred)
    
    # Porcentajes de predicciones por clase real
    cm_percent = cm.astype('float') / cm.sum(axis=1)[:, np.newaxis] * 100
    
    labels = ["Riesgo Bajo", "Riesgo Moderado", "Riesgo Alto"]
    
    fig, ax = plt.subplots(figsize=(7, 6))
    
    # Anotaciones complejas mostrando números absolutos y porcentajes
    annot_labels = np.empty_like(cm, dtype=object)
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            annot_labels[i, j] = f"{cm[i, j]}\n({cm_percent[i, j]:.1f}%)"
            
    sns.heatmap(
        cm_percent, 
        annot=annot_labels, 
        fmt="", 
        cmap="Blues", 
        xticklabels=labels, 
        yticklabels=labels,
        cbar=True,
        square=True,
        ax=ax
    )
    
    ax.set_title("Matriz de Confusión (Test Set)\n(Porcentajes normalizados por fila)", pad=15, fontweight="bold")
    ax.set_xlabel("Predicción del Modelo", labelpad=10, fontweight="semibold")
    ax.set_ylabel("Clase Real (Estudiante)", labelpad=10, fontweight="semibold")
    
    plt.tight_layout()
    cm_fig_path = os.path.join(reports_dir, "confusion_matrix.png")
    plt.savefig(cm_fig_path, dpi=150, facecolor='white')
    plt.close()
    logger.info(f"Matriz de confusión guardada en: {cm_fig_path}")
    
    # -----------------------------------------------------------------
    # GRAFICO B: IMPORTANCIA DE LAS CARACTERÍSTICAS
    # -----------------------------------------------------------------
    logger.info("Generando gráfico de Importancia de las Características...")
    # Extraer el clasificador del pipeline
    classifier = model.named_steps["classifier"]
    importances = classifier.feature_importances_
    
    # Crear DataFrame de importancia
    df_importance = pd.DataFrame({
        "Característica": FEATURE_COLS,
        "Importancia": importances
    }).sort_values(by="Importancia", ascending=False)
    
    fig, ax = plt.subplots(figsize=(9, 6))
    sns.barplot(
        x="Importancia", 
        y="Característica", 
        data=df_importance, 
        palette="viridis", 
        ax=ax
    )
    
    # Añadir etiquetas de valor a las barras
    for p in ax.patches:
        width = p.get_width()
        ax.text(
            width + 0.005,
            p.get_y() + p.get_height() / 2,
            f"{width:.4f}",
            va="center"
        )
        
    ax.set_title("Importancia de las Características (Random Forest)", pad=15, fontweight="bold")
    ax.set_xlabel("Puntaje de Importancia (Gini Importance / Mean Decrease in Impurity)", labelpad=10, fontweight="semibold")
    ax.set_ylabel("Variable Predictora", labelpad=10, fontweight="semibold")
    
    plt.tight_layout()
    fi_fig_path = os.path.join(reports_dir, "feature_importance.png")
    plt.savefig(fi_fig_path, dpi=150, facecolor='white')
    plt.close()
    logger.info(f"Gráfico de importancia de características guardado en: {fi_fig_path}")
    
    # -----------------------------------------------------------------
    # GRAFICO C: CURVA DE APRENDIZAJE
    # -----------------------------------------------------------------
    logger.info("Generando gráfico de Curvas de Aprendizaje...")
    # Calcular curvas de aprendizaje usando F1 Macro (consistente con el entrenamiento)
    train_sizes, train_scores, test_scores = learning_curve(
        model, 
        X, 
        y, 
        cv=5, 
        scoring="f1_macro", 
        n_jobs=-1, 
        train_sizes=np.linspace(0.1, 1.0, 6),
        random_state=42
    )
    
    # Calcular medias y desviaciones estándar
    train_mean = np.mean(train_scores, axis=1)
    train_std = np.std(train_scores, axis=1)
    test_mean = np.mean(test_scores, axis=1)
    test_std = np.std(test_scores, axis=1)
    
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Graficar curvas
    ax.plot(train_sizes, train_mean, 'o-', color="crimson", label="Entrenamiento (F1 Train)")
    ax.fill_between(train_sizes, train_mean - train_std, train_mean + train_std, alpha=0.15, color="crimson")
    
    ax.plot(train_sizes, test_mean, 's-', color="royalblue", label="Validación Cruzada (F1 CV)")
    ax.fill_between(train_sizes, test_mean - test_std, test_mean + test_std, alpha=0.15, color="royalblue")
    
    ax.set_title("Curva de Aprendizaje del Modelo (Random Forest)", pad=15, fontweight="bold")
    ax.set_xlabel("Tamaño del Conjunto de Entrenamiento (Muestras)", labelpad=10, fontweight="semibold")
    ax.set_ylabel("Score F1-Macro", labelpad=10, fontweight="semibold")
    ax.legend(loc="best")
    ax.grid(True, linestyle="--", alpha=0.6)
    
    plt.tight_layout()
    lc_fig_path = os.path.join(reports_dir, "learning_curve.png")
    plt.savefig(lc_fig_path, dpi=150, facecolor='white')
    plt.close()
    logger.info(f"Curvas de aprendizaje guardadas en: {lc_fig_path}")


def main():
    logger.info("=== INICIANDO EVALUACIÓN VISUAL DEL MODELO ===")
    try:
        df, model = load_data_and_model()
        generate_plots(df, model)
        logger.info("=== EVALUACIÓN VISUAL COMPLETADA CON ÉXITO ===")
    except Exception as e:
        logger.critical(f"La evaluación visual falló debido a: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
