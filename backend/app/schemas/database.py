from pydantic import BaseModel, Field
from typing import Optional, List, Any, Dict
from datetime import datetime

# Database Connection Schemas
class DatabaseConnectionBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255, description="User-friendly name for the database")
    database_type: str = Field(default="postgresql", description="Database type")

class DatabaseConnectionCreate(DatabaseConnectionBase):
    connection_url: str = Field(..., description="Database connection URL")

class DatabaseConnectionCreateDetailed(BaseModel):
    """Alternative schema for detailed connection parameters"""
    name: str = Field(..., min_length=1, max_length=255, description="User-friendly name for the database")
    host: str = Field(..., description="Database host")
    port: int = Field(..., ge=1, le=65535, description="Database port")
    database_name: str = Field(..., description="Database name")
    username: str = Field(..., description="Database username")
    password: str = Field(..., description="Database password")
    database_type: str = Field(default="postgresql", description="Database type")

class DatabaseConnectionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    host: Optional[str] = None
    port: Optional[int] = Field(None, ge=1, le=65535)
    database_name: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    database_type: Optional[str] = None

class DatabaseConnectionResponse(DatabaseConnectionBase):
    id: int
    user_id: int
    host: Optional[str] = None
    port: Optional[int] = None
    database_name: Optional[str] = None
    username: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Database Chat Schemas
class DatabaseChatBase(BaseModel):
    title: str = Field(default="Database Chat", max_length=255)

class DatabaseChatCreate(DatabaseChatBase):
    pass  # database_connection_id comes from URL path parameter

class DatabaseChatUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=255)

class DatabaseChatResponse(DatabaseChatBase):
    id: int
    database_connection_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Database Chat Message Schemas
class DatabaseChatMessageBase(BaseModel):
    user_message: str = Field(..., description="User's natural language query")

class DatabaseChatMessageCreate(DatabaseChatMessageBase):
    pass

class DatabaseChatMessageResponse(DatabaseChatMessageBase):
    id: int
    chat_id: int
    sql_query: Optional[str] = None
    query_result: Optional[str] = None
    ai_response: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class DatabaseQueryRequest(BaseModel):
    user_message: str = Field(..., description="User's natural language query")
    chat_id: int = Field(..., description="Chat ID for the conversation")

class DatabaseQueryResponse(BaseModel):
    user_message: str
    sql_query: str
    query_result: List[Dict[str, Any]]
    ai_response: str
    message_id: int
