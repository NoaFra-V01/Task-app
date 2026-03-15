import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.crud import create_user
from app.auth.schemas import UserRegister
from app.auth.security import create_access_token
from app.database import Base, get_db
from app.main import app

# StaticPool : toutes les connexions partagent la même DB in-memory
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db(setup_db):
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client(setup_db) -> TestClient:
    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def test_user(db):
    return create_user(db, UserRegister(username="testuser", password="password123"))


@pytest.fixture
def auth_headers(test_user):
    token = create_access_token(test_user.id, test_user.username)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def second_user(db):
    return create_user(db, UserRegister(username="seconduser", password="password456"))


@pytest.fixture
def second_auth_headers(second_user):
    token = create_access_token(second_user.id, second_user.username)
    return {"Authorization": f"Bearer {token}"}
