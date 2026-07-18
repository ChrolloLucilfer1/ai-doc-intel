import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_user
from app.db.database import Base, get_db
from app.db.models import User
from app.main import app

# In-memory SQLite keeps tests fast and dependency-free; production uses Postgres.
TEST_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def _reset_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def auth_client(client):
    """A TestClient with a registered+logged-in user, bypassing password auth."""
    client.post("/auth/register", json={"email": "tester@example.com", "password": "supersecret"})
    db = TestingSessionLocal()
    user = db.query(User).filter(User.email == "tester@example.com").first()
    db.close()

    app.dependency_overrides[get_current_user] = lambda: user
    yield client
    del app.dependency_overrides[get_current_user]
