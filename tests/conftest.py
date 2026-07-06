import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

import app.main as main_module
from app.database import Base, get_db
from app.main import app


@pytest.fixture(autouse=True)
def no_real_notion_calls(monkeypatch):
    for key in ("NOTION_API_KEY", "NOTION_ACCOUNTS_DB_ID", "NOTION_HOLDINGS_DB_ID"):
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    # main.py's lifespan calls Base.metadata.create_all(bind=engine) using the
    # module-level `engine` it imported from app.database; point that at our
    # in-memory engine too, otherwise starting TestClient touches the real
    # default sqlite file on disk as a side effect.
    monkeypatch.setattr(main_module, "engine", engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
