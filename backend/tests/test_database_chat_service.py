import pytest
import json
from unittest.mock import MagicMock, patch, AsyncMock
from backend.app.services.database_chat_service import DatabaseChatService

@pytest.fixture
def db_chat_service():
    return DatabaseChatService()

@pytest.mark.asyncio
async def test_generate_sql_query(db_chat_service):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "SELECT * FROM users LIMIT 5;"}}]
    }

    with patch('httpx.AsyncClient.post', return_value=mock_response):
        sql = await db_chat_service.generate_sql_query(
            "Show me 5 users",
            "Table: users (id, name, email)",
            "postgresql"
        )
        assert sql == "SELECT * FROM users LIMIT 5;"

@pytest.mark.asyncio
async def test_generate_sql_query_with_markdown(db_chat_service):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "```sql\nSELECT * FROM users;\n```"}}]
    }

    with patch('httpx.AsyncClient.post', return_value=mock_response):
        sql = await db_chat_service.generate_sql_query(
            "Show me users",
            "Table: users",
            "sqlite"
        )
        assert sql == "SELECT * FROM users;"

@pytest.mark.asyncio
async def test_generate_query_response(db_chat_service):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "There are 2 users in the database."}}]
    }

    query_result = [{"name": "User 1"}, {"name": "User 2"}]

    with patch('httpx.AsyncClient.post', return_value=mock_response):
        response = await db_chat_service.generate_query_response(
            "How many users?",
            "SELECT count(*) FROM users;",
            query_result
        )
        assert "2 users" in response

@pytest.mark.asyncio
async def test_execute_database_query_security(db_chat_service):
    connection_data = {"database_type": "sqlite", "database_name": ":memory:"}

    # DROP should be blocked
    with pytest.raises(ValueError, match="dangerous keyword"):
        # We need a query that starts with SELECT but contains DROP to trigger the keyword check
        await db_chat_service.execute_database_query(connection_data, "SELECT * FROM users; DROP TABLE users;")

    # Non-SELECT should be blocked
    with pytest.raises(ValueError, match="Only SELECT queries are allowed"):
        await db_chat_service.execute_database_query(connection_data, "INSERT INTO users (name) VALUES ('hacker');")

@pytest.mark.asyncio
async def test_get_sqlite_schema(db_chat_service):
    import sqlite3
    import tempfile
    import os

    # Create a temporary sqlite db
    fd, path = tempfile.mkstemp()
    try:
        conn = sqlite3.connect(path)
        conn.execute("CREATE TABLE test_table (id INTEGER PRIMARY KEY, name TEXT NOT NULL);")
        conn.close()

        connection_data = {"database_type": "sqlite", "database_name": path}
        schema = await db_chat_service.get_sqlite_schema(connection_data)

        assert "Table: test_table" in schema
        assert "id: INTEGER" in schema
        assert "name: TEXT" in schema
    finally:
        os.close(fd)
        os.unlink(path)
