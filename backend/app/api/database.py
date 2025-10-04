from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import json
import os
import logging
from cryptography.fernet import Fernet
from typing import Dict, Any, List
import httpx
from urllib.parse import parse_qs, urlparse
import psycopg2
import pymysql
import sqlite3

from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..models.database import DatabaseConnection, DatabaseChat, DatabaseChatMessage
from ..schemas.database import (
    DatabaseConnectionCreate,
    DatabaseConnectionCreateDetailed,
    DatabaseConnectionUpdate,
    DatabaseConnectionResponse,
    DatabaseChatCreate,
    DatabaseChatUpdate,
    DatabaseChatResponse,
    DatabaseChatMessageResponse,
    DatabaseQueryRequest,
    DatabaseQueryResponse
)
from ..models.user import User

router = APIRouter(prefix="/database", tags=["database"])
logger = logging.getLogger(__name__)

# Encryption key for database credentials (should be from environment variables)
ENCRYPTION_KEY = os.getenv("DATABASE_ENCRYPTION_KEY")
if not ENCRYPTION_KEY:
    ENCRYPTION_KEY = Fernet.generate_key().decode()
    logger.warning("DATABASE_ENCRYPTION_KEY not set, using temporary key. Set this in production!")
fernet = Fernet(ENCRYPTION_KEY.encode() if isinstance(ENCRYPTION_KEY, str) else ENCRYPTION_KEY)

def encrypt_connection_string(connection_data: dict) -> str:
    """Encrypt database connection credentials"""
    connection_json = json.dumps(connection_data)
    encrypted_data = fernet.encrypt(connection_json.encode())
    return encrypted_data.decode()

def decrypt_connection_string(encrypted_data: str) -> dict:
    """Decrypt database connection credentials"""
    decrypted_data = fernet.decrypt(encrypted_data.encode())
    return json.loads(decrypted_data.decode())

def parse_database_url(url: str) -> dict:
    """Parse database URL into connection components"""
    from urllib.parse import urlparse
    
    parsed = urlparse(url)
    
    # Extract database type from scheme
    database_type = parsed.scheme
    if database_type == "postgres":
        database_type = "postgresql"
    
    connection_data = {
        "database_type": database_type,
        "host": parsed.hostname,
        "port": parsed.port,
        "database_name": parsed.path.lstrip('/'),
        "username": parsed.username,
        "password": parsed.password
    }
    
    # Handle query parameters for special cases (like SSL mode for PostgreSQL)
    if parsed.query:
        query_params = parse_qs(parsed.query)
        connection_data["extra_params"] = query_params
    
    return connection_data

def test_database_connection(connection_data: dict) -> bool:
    """Test if database connection is valid"""
    try:
        logger.info(f"Testing connection with data: {list(connection_data.keys())}")
        db_type = connection_data.get("database_type", "postgresql")
        logger.info(f"Database type: {db_type}")
        
        if db_type == "postgresql":
            # If we have the original URL, use it directly for PostgreSQL
            if "original_url" in connection_data:
                logger.info("Using original URL for PostgreSQL connection test")
                connection_url = connection_data["original_url"]
                import psycopg2
                conn = psycopg2.connect(connection_url)
                conn.close()
                return True
            else:
                # Use individual parameters
                host = connection_data.get("host")
                port = connection_data.get("port")
                database = connection_data.get("database_name")
                username = connection_data.get("username")
                password = connection_data.get("password")
                
                import psycopg2
                conn = psycopg2.connect(
                    host=host,
                    port=port,
                    database=database,
                    user=username,
                    password=password
                )
                conn.close()
                return True
        elif db_type == "mysql":
            host = connection_data.get("host")
            port = connection_data.get("port")
            database = connection_data.get("database_name")
            username = connection_data.get("username")
            password = connection_data.get("password")
            
            import pymysql
            conn = pymysql.connect(
                host=host,
                port=port,
                database=database,
                user=username,
                password=password
            )
            conn.close()
            return True
        elif db_type == "sqlite":
            database = connection_data.get("database_name")
            import sqlite3
            conn = sqlite3.connect(database)
            conn.close()
            return True
        else:
            logger.error(f"Unsupported database type: {db_type}")
            return False
    except Exception as e:
        logger.error(f"Database connection test failed: {str(e)}")
        return False

@router.post("/connections", response_model=DatabaseConnectionResponse)
async def create_database_connection(
    connection_data: DatabaseConnectionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new database connection using URL"""
    try:
        # Parse the database URL
        connection_dict = parse_database_url(connection_data.connection_url)
        connection_dict["name"] = connection_data.name
        
        # Test the connection first
        if not test_database_connection(connection_dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to connect to database. Please check your connection URL."
            )
        
        # Store the original URL for future use
        connection_dict["original_url"] = connection_data.connection_url
        
        # Encrypt the connection string
        encrypted_connection = encrypt_connection_string(connection_dict)
        
        # Create the database connection record
        db_connection = DatabaseConnection(
            user_id=current_user.id,
            name=connection_data.name,
            connection_string=encrypted_connection,
            database_type=connection_data.database_type,
            host=connection_data.host,
            port=connection_data.port,
            database_name=connection_data.database_name,
            username=connection_data.username
        )
        
        db.add(db_connection)
        db.commit()
        db.refresh(db_connection)
        
        logger.info(f"Database connection created: {db_connection.id} for user {current_user.id}")
        return db_connection
        
    except Exception as e:
        logger.error(f"Error creating database connection: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create database connection: {str(e)}"
        )

@router.get("/connections", response_model=List[DatabaseConnectionResponse])
async def get_database_connections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all database connections for the current user"""
    try:
        connections = db.query(DatabaseConnection).filter(
            DatabaseConnection.user_id == current_user.id
        ).all()
        return connections
    except Exception as e:
        logger.error(f"Error fetching database connections: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch database connections"
        )

@router.get("/connections/{connection_id}", response_model=DatabaseConnectionResponse)
async def get_database_connection(
    connection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific database connection"""
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    return connection

@router.put("/connections/{connection_id}", response_model=DatabaseConnectionResponse)
async def update_database_connection(
    connection_id: int,
    connection_update: DatabaseConnectionUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update a database connection"""
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    try:
        # Update fields if provided
        update_data = connection_update.dict(exclude_unset=True)
        if update_data:
            # If credentials are being updated, test the new connection
            if any(key in update_data for key in ['host', 'port', 'database_name', 'username', 'password']):
                # Get current decrypted data
                current_data = decrypt_connection_string(connection.connection_string)
                # Update with new data
                current_data.update(update_data)
                
                # Test the updated connection
                if not test_database_connection(current_data):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Failed to connect to database with updated credentials"
                    )
                
                # Encrypt and save the updated connection string
                connection.connection_string = encrypt_connection_string(current_data)
            
            # Update other fields
            for field, value in update_data.items():
                if field != 'password' and hasattr(connection, field):
                    setattr(connection, field, value)
        
        db.commit()
        db.refresh(connection)
        return connection
        
    except Exception as e:
        logger.error(f"Error updating database connection: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update database connection: {str(e)}"
        )

@router.delete("/connections/{connection_id}")
async def delete_database_connection(
    connection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a database connection"""
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    try:
        db.delete(connection)
        db.commit()
        return {"message": "Database connection deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting database connection: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete database connection"
        )

@router.post("/connections/from-url", response_model=DatabaseConnectionResponse)
async def create_database_connection_from_url(
    connection_data: DatabaseConnectionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new database connection from connection URL (simplified endpoint)"""
    try:
        # Parse the database URL
        connection_dict = parse_database_url(connection_data.connection_url)
        
        # Store the original URL for future use
        connection_dict["original_url"] = connection_data.connection_url
        
        # Test the connection first
        if not test_database_connection(connection_dict):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to connect to database. Please check your connection URL."
            )
        
        # Encrypt the connection string
        encrypted_connection = encrypt_connection_string(connection_dict)
        
        # Create the database connection record
        db_connection = DatabaseConnection(
            user_id=current_user.id,
            name=connection_data.name,
            connection_string=encrypted_connection,
            database_type=connection_dict.get("database_type", "postgresql"),
            host=connection_dict.get("host"),
            port=connection_dict.get("port"),
            database_name=connection_dict.get("database_name"),
            username=connection_dict.get("username")
        )
        
        db.add(db_connection)
        db.commit()
        db.refresh(db_connection)
        
        logger.info(f"Database connection created from URL: {db_connection.id} for user {current_user.id}")
        return db_connection
        
    except Exception as e:
        logger.error(f"Error creating database connection from URL: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create database connection: {str(e)}"
        )

# Chat endpoints
@router.post("/connections/{connection_id}/chats", response_model=DatabaseChatResponse)
async def create_database_chat(
    connection_id: int,
    chat_data: DatabaseChatCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new database chat session"""
    # Verify the connection exists and belongs to the user
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    try:
        db_chat = DatabaseChat(
            database_connection_id=connection_id,
            user_id=current_user.id,
            title=chat_data.title
        )
        
        db.add(db_chat)
        db.commit()
        db.refresh(db_chat)
        
        logger.info(f"Database chat created: {db_chat.id} for connection {connection_id}")
        return db_chat
        
    except Exception as e:
        logger.error(f"Error creating database chat: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create database chat"
        )

@router.get("/connections/{connection_id}/chats", response_model=List[DatabaseChatResponse])
async def get_database_chats(
    connection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all chat sessions for a database connection"""
    # Verify the connection exists and belongs to the user
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    chats = db.query(DatabaseChat).filter(
        DatabaseChat.database_connection_id == connection_id,
        DatabaseChat.user_id == current_user.id
    ).all()
    
    return chats

@router.get("/chats/{chat_id}/messages", response_model=List[DatabaseChatMessageResponse])
async def get_chat_messages(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all messages for a database chat"""
    # Verify the chat exists and belongs to the user
    chat = db.query(DatabaseChat).filter(
        DatabaseChat.id == chat_id,
        DatabaseChat.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database chat not found"
        )
    
    messages = db.query(DatabaseChatMessage).filter(
        DatabaseChatMessage.chat_id == chat_id
    ).order_by(DatabaseChatMessage.created_at).all()
    
    return messages

# Database Query Processing
@router.post("/query", response_model=DatabaseQueryResponse)
async def process_database_query(
    query_request: DatabaseQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process a natural language query and return SQL results"""
    # Get the chat and verify ownership
    chat = db.query(DatabaseChat).filter(
        DatabaseChat.id == query_request.chat_id,
        DatabaseChat.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat not found"
        )
    
    # Get the database connection
    connection = db.query(DatabaseConnection).filter(
        DatabaseConnection.id == chat.database_connection_id,
        DatabaseConnection.user_id == current_user.id
    ).first()
    
    if not connection:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database connection not found"
        )
    
    try:
        # Decrypt connection credentials
        connection_data = decrypt_connection_string(connection.connection_string)
        
        # Get database schema information
        schema_info = await get_database_schema(connection_data)
        
        # Generate SQL query using OpenRouter
        sql_query = await generate_sql_query(
            query_request.user_message,
            schema_info,
            connection_data.get("database_type", "postgresql")
        )
        
        # Execute the query
        query_result = await execute_database_query(connection_data, sql_query)
        
        # Generate AI response
        ai_response = await generate_query_response(
            query_request.user_message,
            sql_query,
            query_result
        )
        
        # Save the message to the chat
        chat_message = DatabaseChatMessage(
            chat_id=query_request.chat_id,
            user_message=query_request.user_message,
            sql_query=sql_query,
            query_result=json.dumps(query_result),
            ai_response=ai_response
        )
        
        db.add(chat_message)
        db.commit()
        db.refresh(chat_message)
        
        return DatabaseQueryResponse(
            user_message=query_request.user_message,
            sql_query=sql_query,
            query_result=query_result,
            ai_response=ai_response,
            message_id=chat_message.id
        )
        
    except Exception as e:
        logger.error(f"Error processing database query: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process query: {str(e)}"
        )

# Helper Functions

async def get_database_schema(connection_data: Dict[str, Any]) -> str:
    """Get the database schema information"""
    try:
        if connection_data["database_type"] == "postgresql":
            return await get_postgresql_schema(connection_data)
        elif connection_data["database_type"] == "mysql":
            return await get_mysql_schema(connection_data)
        elif connection_data["database_type"] == "sqlite":
            return await get_sqlite_schema(connection_data)
        else:
            raise ValueError(f"Unsupported database type: {connection_data['database_type']}")
    except Exception as e:
        logger.error(f"Error getting database schema: {str(e)}")
        return "Schema information unavailable"

async def get_postgresql_schema(connection_data: Dict[str, Any]) -> str:
    """Get PostgreSQL schema information"""
    import psycopg2
    
    # Use original URL if available, otherwise build connection string
    if "original_url" in connection_data:
        conn = psycopg2.connect(connection_data["original_url"])
    else:
        conn_str = f"postgresql://{connection_data['username']}:{connection_data['password']}@{connection_data['host']}:{connection_data['port']}/{connection_data['database']}"
        conn = psycopg2.connect(conn_str)
    
    try:
        cursor = conn.cursor()
        
        # Get tables and their columns
        cursor.execute("""
            SELECT 
                table_name, 
                column_name, 
                data_type, 
                is_nullable,
                column_default
            FROM information_schema.columns 
            WHERE table_schema = 'public'
            ORDER BY table_name, ordinal_position;
        """)
        
        schema_info = {}
        for table_name, column_name, data_type, is_nullable, column_default in cursor.fetchall():
            if table_name not in schema_info:
                schema_info[table_name] = []
            schema_info[table_name].append({
                "column": column_name,
                "type": data_type,
                "nullable": is_nullable == "YES",
                "default": column_default
            })
        
        # Format schema as text
        schema_text = "Database Schema:\n\n"
        for table_name, columns in schema_info.items():
            schema_text += f"Table: {table_name}\n"
            for col in columns:
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                default = f" DEFAULT {col['default']}" if col["default"] else ""
                schema_text += f"  - {col['column']}: {col['type']} {nullable}{default}\n"
            schema_text += "\n"
        
        return schema_text
    
    finally:
        conn.close()

async def get_mysql_schema(connection_data: Dict[str, Any]) -> str:
    """Get MySQL schema information"""
    import pymysql
    
    conn = pymysql.connect(
        host=connection_data['host'],
        port=connection_data['port'],
        user=connection_data['username'],
        password=connection_data['password'],
        database=connection_data['database']
    )
    
    try:
        cursor = conn.cursor()
        
        # Get tables and their columns
        cursor.execute("""
            SELECT 
                table_name, 
                column_name, 
                data_type, 
                is_nullable,
                column_default
            FROM information_schema.columns 
            WHERE table_schema = %s
            ORDER BY table_name, ordinal_position;
        """, (connection_data['database'],))
        
        schema_info = {}
        for table_name, column_name, data_type, is_nullable, column_default in cursor.fetchall():
            if table_name not in schema_info:
                schema_info[table_name] = []
            schema_info[table_name].append({
                "column": column_name,
                "type": data_type,
                "nullable": is_nullable == "YES",
                "default": column_default
            })
        
        # Format schema as text
        schema_text = "Database Schema:\n\n"
        for table_name, columns in schema_info.items():
            schema_text += f"Table: {table_name}\n"
            for col in columns:
                nullable = "NULL" if col["nullable"] else "NOT NULL"
                default = f" DEFAULT {col['default']}" if col["default"] else ""
                schema_text += f"  - {col['column']}: {col['type']} {nullable}{default}\n"
            schema_text += "\n"
        
        return schema_text
    
    finally:
        conn.close()

async def get_sqlite_schema(connection_data: Dict[str, Any]) -> str:
    """Get SQLite schema information"""
    import sqlite3
    
    conn = sqlite3.connect(connection_data['database'])
    
    try:
        cursor = conn.cursor()
        
        # Get all table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema_text = "Database Schema:\n\n"
        
        for (table_name,) in tables:
            # Get table info
            cursor.execute(f"PRAGMA table_info({table_name});")
            columns = cursor.fetchall()
            
            schema_text += f"Table: {table_name}\n"
            for cid, name, type_, notnull, default_value, pk in columns:
                nullable = "NOT NULL" if notnull else "NULL"
                default = f" DEFAULT {default_value}" if default_value else ""
                primary = " PRIMARY KEY" if pk else ""
                schema_text += f"  - {name}: {type_} {nullable}{default}{primary}\n"
            schema_text += "\n"
        
        return schema_text
    
    finally:
        conn.close()

async def generate_sql_query(user_message: str, schema_info: str, database_type: str) -> str:
    """Generate SQL query using OpenRouter API"""
    
    # Get OpenRouter API key from environment
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OpenRouter API key not found in environment variables")
    
    # Prepare the prompt
    prompt = f"""
You are a SQL expert assistant. Your task is to convert natural language questions into SQL queries.

Database Type: {database_type}

{schema_info}

User Question: {user_message}

Generate a SQL query that answers the user's question. Follow these guidelines:
1. Only return the SQL query, no explanations or additional text
2. Use proper {database_type} syntax
3. Be careful with column names and table names
4. Use appropriate WHERE clauses for filtering
5. Limit results to reasonable amounts (use LIMIT clause)
6. For safety, avoid any DDL operations (CREATE, ALTER, DROP)
7. Only use SELECT queries

SQL Query:
"""
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "Database Chat Assistant"
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": "You are a SQL expert. Convert natural language to SQL queries."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.1,
                "max_tokens": 500
            }
        )
        
        if response.status_code != 200:
            raise Exception(f"OpenRouter API error: {response.text}")
        
        result = response.json()
        sql_query = result["choices"][0]["message"]["content"].strip()
        
        # Clean up the SQL query (remove any markdown formatting)
        if sql_query.startswith("```"):
            lines = sql_query.split("\n")
            sql_query = "\n".join(lines[1:-1])  # Remove first and last line (``` markers)
        
        # Remove any remaining backticks or extra formatting
        sql_query = sql_query.replace("`", "").strip()
        
        return sql_query

async def execute_database_query(connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
    """Execute SQL query on the database"""
    
    # Security check: only allow SELECT queries
    sql_upper = sql_query.upper().strip()
    if not sql_upper.startswith("SELECT"):
        raise ValueError("Only SELECT queries are allowed for security reasons")
    
    # Check for dangerous keywords
    dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
    for keyword in dangerous_keywords:
        if keyword in sql_upper:
            raise ValueError(f"Query contains dangerous keyword: {keyword}")
    
    if connection_data["database_type"] == "postgresql":
        return await execute_postgresql_query(connection_data, sql_query)
    elif connection_data["database_type"] == "mysql":
        return await execute_mysql_query(connection_data, sql_query)
    elif connection_data["database_type"] == "sqlite":
        return await execute_sqlite_query(connection_data, sql_query)
    else:
        raise ValueError(f"Unsupported database type: {connection_data['database_type']}")

async def execute_postgresql_query(connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
    """Execute PostgreSQL query"""
    import psycopg2
    import psycopg2.extras
    
    # Use original URL if available, otherwise build connection string
    if "original_url" in connection_data:
        conn = psycopg2.connect(connection_data["original_url"])
    else:
        conn_str = f"postgresql://{connection_data['username']}:{connection_data['password']}@{connection_data['host']}:{connection_data['port']}/{connection_data['database']}"
        conn = psycopg2.connect(conn_str)
    
    try:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute(sql_query)
        
        results = cursor.fetchall()
        return [dict(row) for row in results]
    
    finally:
        conn.close()

async def execute_mysql_query(connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
    """Execute MySQL query"""
    import pymysql.cursors
    
    conn = pymysql.connect(
        host=connection_data['host'],
        port=connection_data['port'],
        user=connection_data['username'],
        password=connection_data['password'],
        database=connection_data['database'],
        cursorclass=pymysql.cursors.DictCursor
    )
    
    try:
        cursor = conn.cursor()
        cursor.execute(sql_query)
        
        results = cursor.fetchall()
        return results
    
    finally:
        conn.close()

async def execute_sqlite_query(connection_data: Dict[str, Any], sql_query: str) -> List[Dict[str, Any]]:
    """Execute SQLite query"""
    import sqlite3
    
    conn = sqlite3.connect(connection_data['database'])
    conn.row_factory = sqlite3.Row  # This allows us to access columns by name
    
    try:
        cursor = conn.cursor()
        cursor.execute(sql_query)
        
        results = cursor.fetchall()
        return [dict(row) for row in results]
    
    finally:
        conn.close()

async def generate_query_response(user_message: str, sql_query: str, query_result: List[Dict[str, Any]]) -> str:
    """Generate a natural language response based on the query results"""
    
    # Get OpenRouter API key from environment
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise ValueError("OpenRouter API key not found in environment variables")
    
    # Prepare the results for the prompt
    if len(query_result) == 0:
        result_text = "No results found."
    elif len(query_result) > 10:
        result_text = f"Found {len(query_result)} results. Here are the first 10:\n"
        result_text += json.dumps(query_result[:10], indent=2)
        result_text += f"\n\n(Showing 10 of {len(query_result)} total results)"
    else:
        result_text = f"Found {len(query_result)} results:\n"
        result_text += json.dumps(query_result, indent=2)
    
    prompt = f"""
User asked: {user_message}

The SQL query executed was:
{sql_query}

Results:
{result_text}

Provide a clear, natural language response to the user's question based on these results. Be concise but informative. If there are many results, summarize the key findings. If no results were found, explain that appropriately.
"""
    
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "Database Chat Assistant"
            },
            json={
                "model": "openai/gpt-3.5-turbo",
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant that explains database query results in natural language."},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.3,
                "max_tokens": 800
            }
        )
        
        if response.status_code != 200:
            raise Exception(f"OpenRouter API error: {response.text}")
        
        result = response.json()
        ai_response = result["choices"][0]["message"]["content"].strip()
        
        return ai_response
