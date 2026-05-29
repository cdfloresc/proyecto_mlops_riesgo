-- =====================================================================
-- SCRIPT DDL - INICIALIZACIÓN DEL ESQUEMA DE BASE DE DATOS (POSTGRESQL)
-- Proyecto: Sistema de Predicción de Riesgo Académico Estudiantil
-- Calidad: Empresarial / MLOps en Producción
-- =====================================================================

-- Nota: Si ejecutas este script de forma manual, asegúrate de crear primero la base de datos
-- CREATE DATABASE db_riesgo;
-- \c db_riesgo;

-- 1. Creación de la Tabla de Logs de Predicciones
CREATE TABLE IF NOT EXISTS prediction_logs (
    id SERIAL PRIMARY KEY,
    input_data JSONB NOT NULL,
    prediction INTEGER NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- 2. Creación de Índices para Optimización en Producción
-- Índice por marca de tiempo para acelerar búsquedas temporales de monitoreo (data drift, auditorías)
CREATE INDEX IF NOT EXISTS idx_prediction_logs_timestamp 
ON prediction_logs (timestamp DESC);

-- Índice por nivel de predicción para facilitar agregaciones estadísticas rápidas
CREATE INDEX IF NOT EXISTS idx_prediction_logs_prediction 
ON prediction_logs (prediction);

-- 3. Comentario de documentación en base de datos (buenas prácticas corporativas)
COMMENT ON TABLE prediction_logs IS 'Bitácora de auditoría que registra los datos demográficos/conductuales de entrada y las predicciones de nivel de riesgo académico en producción.';
COMMENT ON COLUMN prediction_logs.input_data IS 'Datos de comportamiento del estudiante en formato estructurado JSONB.';
COMMENT ON COLUMN prediction_logs.prediction IS 'Nivel de riesgo predicho por el modelo RandomForest (0: Bajo, 1: Moderado, 2: Alto).';
COMMENT ON COLUMN prediction_logs.timestamp IS 'Marca temporal exacta con zona horaria de la inferencia realizada.';
