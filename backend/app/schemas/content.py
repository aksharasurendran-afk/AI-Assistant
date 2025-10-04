from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


class ContentBase(BaseModel):
    url: str
    content_type: Optional[str] = None


class ContentCreate(ContentBase):
    pass


class ManualTranscriptCreate(BaseModel):
    url: str
    transcript: str
    title: Optional[str] = None
    description: Optional[str] = None


class YouTubeAdvancedCreate(BaseModel):
    url: str
    add_video_info: Optional[bool] = True
    language_preferences: Optional[List[str]] = ["en", "id"]
    translation_language: Optional[str] = None
    transcript_format: Optional[str] = "text"  # "text" or "chunks"
    chunk_size_seconds: Optional[int] = 120


class ContentResponse(ContentBase):
    id: int
    user_id: int
    title: Optional[str]
    description: Optional[str]
    transcript: Optional[str]
    content_metadata: Optional[Dict[str, Any]]
    vector_id: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ChatSessionBase(BaseModel):
    title: Optional[str] = None
    content_ids: Optional[List[int]] = None


class ChatSessionCreate(ChatSessionBase):
    pass


class ChatSessionResponse(ChatSessionBase):
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True


class ChatMessageBase(BaseModel):
    role: str
    content: str


class ChatMessageCreate(ChatMessageBase):
    session_id: int


class ChatMessageResponse(ChatMessageBase):
    id: int
    session_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    message: str
    session_id: int
    model: Optional[str] = None
    provider: Optional[str] = None  # "ollama" or "openrouter"
    agent_mode: Optional[bool] = False
