import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_erp.db"

engine_test = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

API_KEY = "test-key-123"


@pytest.fixture(autouse=True)
def setup_db(monkeypatch):
    monkeypatch.setattr("app.config.settings.erp_api_key", API_KEY)
    monkeypatch.setattr("app.auth.settings.erp_api_key", API_KEY)
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def headers():
    return {"X-API-Key": API_KEY, "X-Origen": "pytest"}


CLIENTE_BASE = {
    "rfc": "NCA010101AAA",
    "razon_social": "Nodo Cargo Alpha SA de CV",
    "regimen_fiscal": "601 General de Ley Personas Morales",
    "email": "contacto@nodocargo.mx",
    "telefono": "5512345678",
    "credito_dias": 30,
    "credito_limite": 500000,
    "moneda": "MXN",
}
