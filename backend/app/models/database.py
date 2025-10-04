from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from ..core.database import Base

class DatabaseConnection(Base):
    __tablename__ = "database_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)  # User-friendly name for the database
    connection_string = Column(Text, nullable=False)  # Encrypted connection string
    database_type = Column(String(50), nullable=False, default="postgresql")  # postgresql, mysql, etc.
    host = Column(String(255))
    port = Column(Integer)
    database_name = Column(String(255))
    username = Column(String(255))
    # Note: password will be part of encrypted connection_string for security
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship to user
    owner = relationship("User", back_populates="database_connections")

class DatabaseChat(Base):
    __tablename__ = "database_chats"
    
    id = Column(Integer, primary_key=True, index=True)
    database_connection_id = Column(Integer, ForeignKey("database_connections.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), default="Database Chat")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    database_connection = relationship("DatabaseConnection")
    owner = relationship("User", back_populates="database_chats")
    messages = relationship("DatabaseChatMessage", back_populates="chat", cascade="all, delete-orphan")

class DatabaseChatMessage(Base):
    __tablename__ = "database_chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    chat_id = Column(Integer, ForeignKey("database_chats.id"), nullable=False)
    user_message = Column(Text, nullable=False)  # User's natural language query
    sql_query = Column(Text)  # Generated SQL query
    query_result = Column(Text)  # JSON string of query results
    ai_response = Column(Text, nullable=False)  # AI's formatted response
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    chat = relationship("DatabaseChat", back_populates="messages")