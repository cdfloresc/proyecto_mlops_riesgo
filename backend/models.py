import datetime
from sqlalchemy import Column, Integer, JSON, DateTime, func
from database import Base

class PredictionLog(Base):
    """
    Modelo de SQLAlchemy para la tabla de Logs de Predicciones.
    Almacena las solicitudes entrantes de predicción de riesgo estudiantil 
    y el resultado generado por el modelo para fines de auditoría, monitoreo y reentrenamiento.
    """
    __tablename__ = "prediction_logs"

    id = Column(Integer, primary_key=True, index=True)
    input_data = Column(JSON, nullable=False)  # Guarda el JSON completo de los inputs del estudiante
    prediction = Column(Integer, nullable=False)  # Nivel de riesgo predicho (0, 1 o 2)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    def __repr__(self) -> str:
        return f"<PredictionLog id={self.id} prediction={self.prediction} timestamp={self.timestamp}>"
