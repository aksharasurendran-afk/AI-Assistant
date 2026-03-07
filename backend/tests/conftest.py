import pytest
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import MagicMock, AsyncMock

from backend.app.core.database import Base
from backend.app.core.dependencies import get_db
from backend.app.main import app

# Set up test database (in-memory SQLite)
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="session")
def engine():
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return engine

@pytest.fixture(scope="function")
def db_session(engine):
    connection = engine.connect()
    transaction = connection.begin()
    Session = sessionmaker(autocommit=False, autoflush=False, bind=connection)
    session = Session()

    yield session

    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture(scope="function")
def mock_llm_service():
    mock = MagicMock()
    mock.chat_with_context = MagicMock(return_value="Mocked AI Response")
    mock.web_search_and_answer = MagicMock(return_value={
        "answer": "Mocked Search Response",
        "sources": [{"title": "Source 1", "url": "http://example.com"}]
    })
    return mock

@pytest.fixture(scope="function")
def mock_vector_service():
    mock = MagicMock()
    mock.search = MagicMock(return_value=[])
    return mock

@pytest.fixture(scope="function")
def mock_content_processor():
    mock = MagicMock()
    mock.process_url = MagicMock(return_value={"title": "Test Title", "content": "Test Content"})
    return mock
