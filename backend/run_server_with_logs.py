#!/usr/bin/env python3
"""
Run the FastAPI server with proper logging configuration
This ensures streaming logs appear in the terminal
"""

import uvicorn
import logging
import sys
from pathlib import Path

# Add the app directory to Python path
app_dir = Path(__file__).parent
sys.path.insert(0, str(app_dir))

def setup_logging():
    """Configure logging to show in terminal"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('server.log')
        ]
    )

def main():
    """Run server with proper logging"""
    print("🚀 STARTING SERVER WITH STREAMING LOGS")
    print("=" * 60)
    print("The server will show streaming logs in this terminal")
    print("Use the test scripts to trigger streaming")
    print("=" * 60)
    
    # Setup logging
    setup_logging()
    
    # Configure uvicorn to show logs
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            },
        },
        "handlers": {
            "default": {
                "formatter": "default",
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
            },
        },
        "root": {
            "level": "INFO",
            "handlers": ["default"],
        },
    }
    
    print("🌐 Server starting on http://localhost:8000")
    print("📋 API docs: http://localhost:8000/docs")
    print("🔧 Test endpoint: POST /content/ask")
    print("=" * 60)
    
    try:
        uvicorn.run(
            "app.main:app",
            host="0.0.0.0",
            port=8000,
            reload=True,
            log_config=log_config,
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n👋 Server stopped by user")
    except Exception as e:
        print(f"\n❌ Server error: {e}")

if __name__ == "__main__":
    main()