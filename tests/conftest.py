
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import Base, get_db
from app.schemas import AIResponse

import app.main as main_module
import app.database as database_module
import app.api.messages as messages_module
import app.services.idempotency_service as idempotency_module


@pytest.fixture
def client(tmp_path, monkeypatch):

    # 1. Create a temporary database
    database_path = tmp_path / "test_convoai.db"

    database_url = (
        f"sqlite:///{database_path.as_posix()}"
    )

    test_engine = create_engine(
        database_url,
        connect_args={
            "check_same_thread": False
        }
    )

    # 2. Create a testing session factory
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine
    )

    # 3. Create all database tables
    Base.metadata.create_all(
        bind=test_engine
    )

    # 4. Override the database dependency
    def override_get_db():

        db = TestingSessionLocal()

        try:
            yield db

        finally:
            db.close()

    # 5. Redirect direct database usage
    monkeypatch.setattr(
        database_module,
        "SessionLocal",
        TestingSessionLocal
    )

    monkeypatch.setattr(
        database_module,
        "engine",
        test_engine
    )

    monkeypatch.setattr(
        main_module,
        "engine",
        test_engine
    )

    monkeypatch.setattr(
        messages_module,
        "SessionLocal",
        TestingSessionLocal
    )

    monkeypatch.setattr(
        idempotency_module,
        "SessionLocal",
        TestingSessionLocal
    )

    # 6. Replace the real AI service
    async def fake_ai_response(
        content,
        history
    ):

        if "order" in content.lower():

            return AIResponse(
                intent="order_status",
                reply="Please provide your order ID."
            )

        return AIResponse(
            intent="general_support",
            reply="How can I assist you?"
        )

    monkeypatch.setattr(
        messages_module,
        "generate_ai_response",
        fake_ai_response
    )

    # 7. Apply dependency override
    app.dependency_overrides[get_db] = (
        override_get_db
    )

    # 8. Start the testing client
    try:

        with TestClient(app) as test_client:

            yield test_client

    finally:

        # 9. Clean up after testing
        app.dependency_overrides.pop(
            get_db,
            None
        )

        test_engine.dispose()


@pytest.fixture
def conversation_id(client):

    response = client.post(
        "/conversations",
        json={
            "customer_name": "Test Customer"
        }
    )

    assert response.status_code == 201

    return response.json()["id"]
