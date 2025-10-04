from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.config import settings
from .api import auth_router, content_router, chat_router, database_router
from .core.database import engine
from .models import User, Content, ChatSession, ChatMessage, DatabaseConnection, DatabaseChat, DatabaseChatMessage
import logging
import sys

# Configure logging for Docker container with immediate output
logging.basicConfig(
    level=logging.INFO,
    format='🤖 %(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('agentic_rag.log')
    ],
    force=True  # Override any existing handlers
)

# Set logging level for our modules
logging.getLogger('app').setLevel(logging.INFO)
logging.getLogger('app.services').setLevel(logging.INFO)

# Force stdout to be unbuffered
sys.stdout.reconfigure(line_buffering=True)

# Ensure immediate flushing for Docker logs
for handler in logging.getLogger().handlers:
    if isinstance(handler, logging.StreamHandler):
        handler.setLevel(logging.INFO)
        handler.flush = lambda: (sys.stdout.flush(), sys.stderr.flush())
logger = logging.getLogger(__name__)

# Test logging immediately
print("🚀 AI Assistant Backend Starting...")
logger.info("🚀 AI Assistant Backend Starting...")
logger.info("📊 Database initialization beginning...")

# Create database tables
User.metadata.create_all(bind=engine)
Content.metadata.create_all(bind=engine)
ChatSession.metadata.create_all(bind=engine)
ChatMessage.metadata.create_all(bind=engine)
DatabaseConnection.metadata.create_all(bind=engine)
DatabaseChat.metadata.create_all(bind=engine)
DatabaseChatMessage.metadata.create_all(bind=engine)

logger.info("✅ Database tables created/verified successfully")
logger.info("🌐 Setting up FastAPI application...")

app = FastAPI(
    title="AI Assistant API",
    description="AI Assistant for URL-based content processing and chat",
    version="1.0.0"
)

# Add CORS middleware with specific origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3100",
        "http://localhost:3000", 
        "http://localhost:3001",
        "http://127.0.0.1:3100",
        "http://0.0.0.0:3100"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logger.info("🌐 CORS configured for frontend origins")

# Include routers
app.include_router(auth_router)
app.include_router(content_router)
app.include_router(chat_router)
app.include_router(database_router)


@app.get("/")
def read_root():
    return {"message": "AI Assistant API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.get("/test-logging")
def test_logging():
    """Test endpoint to verify logging is working"""
    logger.info("🧪 Testing logging functionality...")
    logger.warning("⚠️ This is a test warning message")
    logger.error("❌ This is a test error message")
    print("Direct print statement test")
    
    return {
        "message": "Logging test completed",
        "check_terminal": "Look for log messages in the Docker terminal output"
    }

@app.get("/debug-cors")
def debug_cors():
    """Debug endpoint to check CORS configuration"""
    cors_origins = [
        "http://localhost:3100",
        "http://localhost:3000", 
        "http://localhost:3001",
        "http://127.0.0.1:3100",
        "http://0.0.0.0:3100"
    ]
    
    return {
        "cors_origins": cors_origins,
        "message": "Current CORS configuration"
    }





