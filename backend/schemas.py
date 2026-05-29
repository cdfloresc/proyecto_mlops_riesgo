from pydantic import BaseModel, Field, field_validator
from typing import Optional

class StudentInput(BaseModel):
    """
    Esquema de Validación Pydantic para los datos de entrada del estudiante.
    Define restricciones y tipos de datos estrictos para asegurar la calidad
    de las variables enviadas al modelo de clasificación y evitar excepciones en producción.
    """
    Age: int = Field(..., ge=15, le=20, description="Edad del estudiante (Rango típico: 15-20)")
    Gender: int = Field(..., ge=0, le=1, description="Género (0: Femenino, 1: Masculino)")
    Ethnicity: int = Field(..., ge=0, le=3, description="Origen Étnico (0: Caucásico, 1: Afroamericano, 2: Asiático, 3: Otro)")
    ParentalEducation: int = Field(..., ge=0, le=4, description="Nivel de educación parental (0: Ninguno a 4: Posgrado)")
    StudyTimeWeekly: float = Field(..., ge=0.0, le=30.0, description="Horas de estudio semanales (0 a 30 horas)")
    Absences: int = Field(..., ge=0, le=30, description="Número de ausencias escolares en el año (0 a 30 faltas)")
    Tutoring: int = Field(..., ge=0, le=1, description="Participación en tutorías adicionales (0: No, 1: Sí)")
    ParentalSupport: int = Field(..., ge=0, le=4, description="Nivel de apoyo escolar por parte de padres (0: Ninguno a 4: Muy Alto)")
    Extracurricular: int = Field(..., ge=0, le=1, description="Participación en actividades extracurriculares (0: No, 1: Sí)")
    Sports: int = Field(..., ge=0, le=1, description="Participación en deportes escolares (0: No, 1: Sí)")
    Music: int = Field(..., ge=0, le=1, description="Participación en educación musical (0: No, 1: Sí)")
    Volunteering: int = Field(..., ge=0, le=1, description="Participación en voluntariados (0: No, 1: Sí)")

    model_config = {
        "json_schema_extra": {
            "example": {
                "Age": 17,
                "Gender": 1,
                "Ethnicity": 0,
                "ParentalEducation": 2,
                "StudyTimeWeekly": 19.8,
                "Absences": 7,
                "Tutoring": 1,
                "ParentalSupport": 2,
                "Extracurricular": 0,
                "Sports": 0,
                "Music": 1,
                "Volunteering": 0
            }
        }
    }


class PredictionResponse(BaseModel):
    """
    Esquema de respuesta de la API que retorna la predicción del modelo.
    """
    prediction: int = Field(..., description="Nivel de riesgo académico predicho (0: Bajo, 1: Moderado, 2: Alto)")
    risk_label: str = Field(..., description="Etiqueta legible de la predicción de riesgo")
    student_details: Optional[dict] = Field(None, description="Resumen de variables clave validadas")
