from pydantic_settings import BaseSettings
from typing import Optional, List, Union
from pydantic import field_validator
import os
import json


class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = "postgresql://user:password@localhost/ai_assistant"
    
    # JWT
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Qdrant
    QDRANT_URL: str = "http://localhost:6333"
    QDRANT_COLLECTION_NAME: str = "ai_assistant_content"
    
    # LLM Configuration
    LLM_PROVIDER: str = "openrouter"  # or "gemini" or "ollama" or "groq"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:1b"
    GEMINI_API_KEY: Optional[str] = None
    
    # Groq
    GROQ_API_KEY: Optional[str] = None
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_DEFAULT_MODEL: str = "llama3-8b-8192"
    
    # OpenRouter
    OPENROUTER_API_KEY: Optional[str] = None
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_DEFAULT_MODEL: str = "openai/gpt-4o"
    OPENROUTER_SITE_URL: Optional[str] = None
    OPENROUTER_SITE_NAME: Optional[str] = None
    
    # OpenAI (Whisper)
    OPENAI_API_KEY: Optional[str] = None  # Optional; no longer required if using local Whisper
    
    # YouTube Data API v3 (Optional - improves metadata quality)
    YOUTUBE_API_KEY: Optional[str] = None
    
    # Local Whisper (faster-whisper)
    WHISPER_MODEL_SIZE: str = "medium"  # tiny, base, small, medium, large-v2, distil-* etc.
    WHISPER_COMPUTE_TYPE: str = "int8"   # float32, float16, int8
    WHISPER_DEVICE: str = "cpu"          # cpu or cuda
    
    # Nomic Embeddings
    NOMIC_API_KEY: Optional[str] = None
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # CORS
    BACKEND_CORS_ORIGINS: Union[List[str], str] = ["http://localhost:3000", "http://localhost:3001", "http://localhost:3100", "http://127.0.0.1:3100"]
    
    @field_validator('BACKEND_CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from various input formats"""
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            # Try JSON parsing first
            if v.startswith('['):
                try:
                    return json.loads(v)
                except json.JSONDecodeError:
                    pass
            # Handle comma-separated values
            if ',' in v:
                return [origin.strip() for origin in v.split(',')]
            # Single origin
            return [v.strip()]
        return v
    
    @property 
    def parsed_cors_origins(self) -> List[str]:
        """Get CORS origins as a list"""
        if isinstance(self.BACKEND_CORS_ORIGINS, list):
            return self.BACKEND_CORS_ORIGINS
        elif isinstance(self.BACKEND_CORS_ORIGINS, str):
            return [self.BACKEND_CORS_ORIGINS]
        return ["http://localhost:3000", "http://localhost:3001", "http://localhost:8000"]
    
    # File Upload
    MAX_FILE_SIZE: int = 100 * 1024 * 1024  # 100MB
    UPLOAD_DIR: str = "uploads"
    
    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra fields in .env file


settings = Settings()





