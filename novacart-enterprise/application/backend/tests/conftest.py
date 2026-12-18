import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Force safe test configuration BEFORE importing the application.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

os.environ["DATABASE_URL"] = "sqlite:///./novacart-test-bootstrap.db"
os.environ["REDIS_URL"] = "redis://127.0.0.1:6379/15"
os.environ["APP_VERSION"] = "1.0.0"

from app.database import Base, get_db
from app.models import Product
from app.main import app
import app.main as main_module


TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=TEST_ENGINE,
    autoflush=False,
    autocommit=False,
)


class FakeRedis:
    def ping(self):
        return True

    def get(self, key):
        return None

    def setex(self, key, ttl, value):
        return True

    def close(self):
        return None


@pytest.fixture
def db_session():
    Base.metadata.create_all(bind=TEST_ENGINE)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture
def client(db_session, monkeypatch):
    monkeypatch.setattr(main_module, "cache", FakeRedis())

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # Do not enter TestClient context: skip application lifespan.
    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()


@pytest.fixture
def product(db_session):
    item = Product(
        sku="TEST-NC-001",
        name="Test NovaBook",
        description="Isolated test product",
        price=__import__("decimal").Decimal("1000.00"),
        stock=10,
        active=True,
    )
    db_session.add(item)
    db_session.commit()
    db_session.refresh(item)
    return item
