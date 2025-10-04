# AI Assistant

A full-stack AI-powered assistant that can process various types of content including YouTube videos, websites, audio files, and PDFs. It uses RAG (Retrieval-Augmented Generation) to provide intelligent responses based on uploaded content.

## ✨ Features

- 🎥 **YouTube Video Processing**: Extract transcripts and generate summaries
- 🌐 **Website Content Extraction**: Process and analyze web content  
- 🎵 **Audio File Transcription**: Upload and transcribe audio files using local Whisper
- 📄 **PDF Processing**: Extract and analyze PDF documents
- 💾 **Google Drive Integration**: Process files from Google Drive
- 💬 **Intelligent Chat**: Chat with your content using RAG
- 🔍 **Vector Search**: Powered by Qdrant vector database
- 🤖 **Multiple LLM Support**: Ollama (local), OpenRouter, and Google Gemini

## 🏗️ Architecture

### Backend (FastAPI)
- **Framework**: FastAPI with SQLAlchemy
- **Database**: PostgreSQL for metadata, Qdrant for vectors
- **LLM Integration**: Ollama, OpenRouter, Google Gemini
- **Content Processing**: YouTube, Web, Audio, PDF, Google Drive

### Frontend (React)
- **Framework**: React 18 with React Router
- **State Management**: React Query
- **UI**: Tailwind CSS with Lucide icons
- **Authentication**: JWT-based

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- Node.js 16+
- PostgreSQL
- Docker (optional, for services)

### Option 1: Automated Setup (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd AI-assistant

# Run the automated setup script
python setup_and_fix.py

# Start all services
./start_all.sh
```

### Option 2: Manual Setup

#### 1. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
python init_db.py

# Start backend server
python start_backend.py
```

#### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

#### 3. External Services

**PostgreSQL Database:**
```bash
# Using Docker
docker run -d --name postgres-ai \
  -e POSTGRES_USER=ai_user \
  -e POSTGRES_PASSWORD=ai_password \
  -e POSTGRES_DB=ai_assistant \
  -p 5432:5432 postgres:13
```

**Qdrant Vector Database:**
```bash
# Using Docker
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

**Ollama (Optional - for local LLM):**
```bash
# Install Ollama from https://ollama.ai/download
# Pull a model
ollama pull llama3.2:1b
```

## 🔧 Configuration

### Backend Environment Variables (.env)

```bash
# Database
DATABASE_URL=postgresql://ai_user:ai_password@localhost:5432/ai_assistant

# JWT
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Qdrant Vector Database
QDRANT_URL=http://localhost:6333
QDRANT_COLLECTION_NAME=ai_assistant_content

# LLM Configuration
LLM_PROVIDER=ollama  # or "gemini" or "openrouter"
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:1b

# OpenRouter (optional)
OPENROUTER_API_KEY=your-openrouter-key
OPENROUTER_DEFAULT_MODEL=openai/gpt-4o

# Google Gemini (optional)
GEMINI_API_KEY=your-gemini-key

# Local Whisper
WHISPER_MODEL_SIZE=medium
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8

# CORS
BACKEND_CORS_ORIGINS=["http://localhost:3000"]
```

### Frontend Environment Variables (.env)

```bash
REACT_APP_API_URL=http://localhost:8000
```

## 📖 API Documentation

Once the backend is running, visit:
- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc

### Key Endpoints

- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user
- `POST /content/process` - Process URL content
- `POST /content/upload-audio` - Upload audio files
- `GET /content/` - List user content
- `POST /chat/session` - Create chat session
- `POST /chat/message` - Send chat message

## 🛠️ Development

### Backend Development

```bash
cd backend
source .venv/bin/activate

# Run with auto-reload
uvicorn app.main:app --reload --port 8000

# Run tests
pytest

# Format code
black app/
isort app/
```

### Frontend Development

```bash
cd frontend

# Start development server
npm start

# Run tests
npm test

# Build for production
npm run build

# Format code
npm run format  # if configured
```

## 🐛 Troubleshooting

### Common Issues

**1. Database Connection Error**
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env
- Run `python init_db.py` to initialize

**2. Qdrant Connection Error**
- Start Qdrant: `docker run -d --name qdrant -p 6333:6333 qdrant/qdrant`
- Check QDRANT_URL in .env

**3. Frontend Blank Page After Chat Creation**
- ✅ **FIXED**: Chat route now includes Layout wrapper
- Clear browser cache if issue persists

**4. CORS Errors**
- Check BACKEND_CORS_ORIGINS includes frontend URL
- Ensure backend is running on correct port

**5. LLM Provider Issues**
- For Ollama: Ensure service is running and model is pulled
- For OpenRouter/Gemini: Check API keys in .env

### Logs and Debugging

- Backend logs: Check console output
- Frontend logs: Open browser developer console
- Network requests: Check browser Network tab

## 📁 Project Structure

```
AI-assistant/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── core/         # Configuration and database
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   └── services/     # Business logic
│   ├── .env              # Environment variables
│   ├── requirements.txt  # Python dependencies
│   └── start_backend.py  # Backend startup script
├── frontend/
│   ├── src/
│   │   ├── components/   # React components
│   │   ├── contexts/     # React contexts
│   │   ├── pages/        # Page components
│   │   └── services/     # API services
│   ├── package.json      # Node.js dependencies
│   └── tailwind.config.js
├── setup_and_fix.py      # Automated setup script
├── start_all.sh          # Start both services
└── README.md             # This file
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

If you encounter issues:

1. Check the troubleshooting section above
2. Run `python setup_and_fix.py` to reset configuration
3. Check logs for specific error messages
4. Open an issue with detailed error information

## 🎯 Roadmap

- [ ] Batch content processing
- [ ] Advanced search filters
- [ ] Content sharing between users
- [ ] API rate limiting
- [ ] Improved error handling
- [ ] Mobile-responsive UI enhancements
- [ ] Export functionality