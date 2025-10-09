from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
import json
import os
import logging
from cryptography.fernet import Fernet
from typing import Dict, Any, List
import httpx
from urllib.parse import parse_qs, urlparse
import pymysql
import psycopg2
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
from ..services.database_chat_service import DatabaseChatService
from ..services.enhanced_database_chat_service import EnhancedDatabaseChatService

router = APIRouter(prefix="/database", tags=["database"])
logger = logging.getLogger(__name__)

# Initialize database chat services
database_chat_service = DatabaseChatService()
enhanced_database_chat_service = EnhancedDatabaseChatService()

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

@router.delete("/chats/{chat_id}")
async def delete_database_chat(
    chat_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a database chat and all its messages"""
    chat = db.query(DatabaseChat).filter(
        DatabaseChat.id == chat_id,
        DatabaseChat.user_id == current_user.id
    ).first()
    
    if not chat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Database chat not found"
        )
    
    try:
        # Delete all messages in the chat (cascade should handle this, but being explicit)
        db.query(DatabaseChatMessage).filter(DatabaseChatMessage.chat_id == chat_id).delete()
        
        # Delete the chat
        db.delete(chat)
        db.commit()
        
        return {"message": "Database chat deleted successfully"}
    except Exception as e:
        logger.error(f"Error deleting database chat: {str(e)}")
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete database chat"
        )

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
        
        # Use enhanced database chat service with proper Q&A pattern
        result = await enhanced_database_chat_service.process_database_query(
            connection_data,
            query_request.user_message,
            connection_data.get("database_type", "postgresql")
        )
        
        if not result["success"]:
            raise Exception(result["error"])
        
        sql_query = result["sql_query"]
        query_result = result["query_result"]
        ai_response = result["answer"]
        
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

