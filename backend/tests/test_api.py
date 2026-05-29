import pytest
import sys
import os
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Añadir la carpeta del backend al sys.path para resolver importaciones
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app
from database import Base, get_db
import models

# Configuración de base de datos SQLite en memoria para pruebas
# Esto elimina la dependencia de un servidor PostgreSQL activo durante los tests o CI/CD
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL, 
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """
    Sobrescribe el generador de sesiones de base de datos para inyectar
    la conexión de SQLite en memoria durante las pruebas.
    """
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module", autouse=True)
def test_db_setup():
    """
    Fixture de pytest que crea la estructura física de tablas en la base de datos
    de pruebas antes de ejecutar los tests de la API, sobrescribe la dependencia de base de datos
    de FastAPI, y limpia todo al finalizar el módulo.
    """
    # 1. Crear tablas en SQLite en memoria
    Base.metadata.create_all(bind=engine)
    
    # 2. Sobrescribir dependencia get_db en FastAPI
    app.dependency_overrides[get_db] = override_get_db
    
    yield
    
    # 3. Limpieza de tablas
    Base.metadata.drop_all(bind=engine)
    app.dependency_overrides.clear()


@pytest.fixture(scope="module")
def client():
    """
    Fixture que gestiona la instancia de TestClient de FastAPI bajo un bloque
    de contexto 'with'. Esto garantiza que los eventos de ciclo de vida (lifespan)
    de FastAPI se disparen y carguen el clasificador en memoria al iniciar las pruebas.
    """
    with TestClient(app) as c:
        yield c


def test_health_check(client):
    """
    Prueba 3: Verifica que el endpoint de salud (/health) responda correctamente
    con código 200 OK y que devuelva la información del estado.
    """
    response = client.get("/health")
    assert response.status_code == 200
    json_data = response.json()
    assert "status" in json_data
    assert "model_loaded" in json_data


def test_predict_valid_payload(client):
    """
    Prueba 1: Verifica que un payload con datos válidos del estudiante
    sea procesado correctamente por el modelo y retorne código 201 Created
    junto con la estructura de predicción esperada.
    """
    valid_payload = {
        "Age": 17,
        "Gender": 1,
        "Ethnicity": 0,
        "ParentalEducation": 2,
        "StudyTimeWeekly": 19.8,
        "Absences": 7,
        "Tutoring": 1,
        "ParentalSupport": 3,
        "Extracurricular": 0,
        "Sports": 0,
        "Music": 1,
        "Volunteering": 0
    }
    
    response = client.post("/api/v1/predict", json=valid_payload)
    
    # Validar código de respuesta
    assert response.status_code == 201
    
    # Validar llaves y estructura de la respuesta
    json_data = response.json()
    assert "prediction" in json_data
    assert "risk_label" in json_data
    assert "student_details" in json_data
    assert json_data["prediction"] in [0, 1, 2]  # El riesgo debe ser clasificado en 0, 1 o 2


def test_predict_invalid_payload(client):
    """
    Prueba 2: Verifica que un payload con formato inválido o campos faltantes
    sea rechazado por el validador Pydantic del backend antes de la inferencia,
    retornando código 422 Unprocessable Entity.
    """
    # Caso A: Tipo de dato incorrecto (string en lugar de entero en Age)
    invalid_payload_type = {
        "Age": "estudiante_joven",  # Debería ser un entero
        "Gender": 1,
        "Ethnicity": 0,
        "ParentalEducation": 2,
        "StudyTimeWeekly": 19.8,
        "Absences": 7,
        "Tutoring": 1,
        "ParentalSupport": 3,
        "Extracurricular": 0,
        "Sports": 0,
        "Music": 1,
        "Volunteering": 0
    }
    response_type = client.post("/api/v1/predict", json=invalid_payload_type)
    assert response_type.status_code == 422
    
    # Caso B: Falta un campo obligatorio (Absences no está presente)
    invalid_payload_missing = {
        "Age": 17,
        "Gender": 1,
        "Ethnicity": 0,
        "ParentalEducation": 2,
        "StudyTimeWeekly": 19.8,
        # Faltante: "Absences"
        "Tutoring": 1,
        "ParentalSupport": 3,
        "Extracurricular": 0,
        "Sports": 0,
        "Music": 1,
        "Volunteering": 0
    }
    response_missing = client.post("/api/v1/predict", json=invalid_payload_missing)
    assert response_missing.status_code == 422

    # Caso C: Valores fuera del rango de negocio definido en Pydantic (Ausencias negativas)
    invalid_payload_range = {
        "Age": 17,
        "Gender": 1,
        "Ethnicity": 0,
        "ParentalEducation": 2,
        "StudyTimeWeekly": 19.8,
        "Absences": -5,  # Debe ser >= 0
        "Tutoring": 1,
        "ParentalSupport": 3,
        "Extracurricular": 0,
        "Sports": 0,
        "Music": 1,
        "Volunteering": 0
    }
    response_range = client.post("/api/v1/predict", json=invalid_payload_range)
    assert response_range.status_code == 422
