# 🤖 AI Assistant - Complete Intelligence Platform

A comprehensive, portfolio-grade AI web application that transforms diverse content (YouTube videos, audio files, websites, and documents) into interactive, searchable, and educational experiences.

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688.svg?style=flat&logo=fastapi)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/Frontend-React-61DAFB.svg?style=flat&logo=react)](https://reactjs.org/)
[![Qdrant](https://img.shields.io/badge/VectorDB-Qdrant-ff4136.svg?style=flat)](https://qdrant.tech/)
[![Docker](https://img.shields.io/badge/Container-Docker-2496ED.svg?style=flat&logo=docker)](https://www.docker.com/)

---

## 🌟 Project Overview

The **AI Assistant** is designed to be a high-performance, scalable solution for content interaction and learning. By leveraging Retrieval-Augmented Generation (RAG), it allows users to upload various forms of media and engage in context-aware conversations, generate study materials, and even query databases using natural language.

### ✨ Key Features

*   **📹 Multi-Format Content Processing**:
    *   **YouTube**: Automatic transcription with timestamps and metadata extraction.
    *   **Audio/Video**: Speech-to-text conversion for various formats (MP3, WAV, M4A).
    *   **Web Scraping**: Intelligent extraction of content from any website.
    *   **Manual Input**: Direct transcript entry for custom content.
*   **🤖 AI-Powered Chat & RAG**:
    *   **Context-Aware**: Responses are grounded in your uploaded content.
    *   **Agentic Search**: Integrated real-time web search for up-to-date information.
    *   **Multi-Provider**: Support for OpenRouter, Groq, and local Ollama models.
*   **🎓 Learning Tools**:
    *   **Flashcards**: Automatically generate study cards from content.
    *   **Quizzes**: Create multiple-choice tests to verify knowledge.
    *   **Mind Maps**: Visual representations of content structure.
    *   **Comparison**: Analyze and compare multiple pieces of content.
*   **🗄️ Database Chat**:
    *   Query multiple databases using natural language.
    *   Automatic SQL generation and result visualization.
*   **🔐 Secure & Scalable**:
    *   JWT-based authentication and user-specific data isolation.
    *   Dockerized architecture for consistent deployment.

---

## 🔧 Technology Stack

### Backend (Python/FastAPI)
- **Framework**: FastAPI (Async, Pydantic, SQLAlchemy)
- **AI Orchestration**: LangChain & LangGraph
- **Transcription**: Faster-Whisper, yt-dlp, youtube-transcript-api
- **Security**: JWT, bcrypt

### Frontend (React.js)
- **Library**: React 18 with Hooks
- **Styling**: Tailwind CSS & Lucide Icons
- **Data Fetching**: React Query & Axios
- **Navigation**: React Router

### Infrastructure & Storage
- **Primary Database**: SQLite (Dev) / PostgreSQL (Prod)
- **Vector Database**: Qdrant (Semantic Search)
- **Caching**: Redis
- **Containerization**: Docker & Docker Compose

---

## 📁 Project Structure

```text
ai-assistant/
├── 📁 backend/             # FastAPI Application
│   ├── 📁 app/             # API, Core, Models, Schemas, Services
│   ├── Dockerfile          # Backend Container Config
│   └── requirements.txt    # Python Dependencies
├── 📁 frontend/            # React Application
│   ├── 📁 src/             # Components, Pages, Services, Contexts
│   ├── Dockerfile          # Frontend Container Config
│   └── package.json        # Node.js Dependencies
├── 📁 docs/                # Comprehensive Documentation
├── docker-compose.yml      # Multi-container Orchestration
├── env.example             # Environment Template
└── PROJECT_OVERVIEW.py     # Detailed Overview Script
```

---

## 🚀 Getting Started

### Prerequisites
- Docker & Docker Compose
- Node.js 18+ & Python 3.8+ (for local development)
- API Keys: OpenRouter, Groq, or Gemini (optional, if not using local Ollama)

### Setup & Installation

1.  **Clone the repository**:
    ```bash
    git clone <repository-url>
    cd ai-assistant
    ```

2.  **Configure Environment**:
    ```bash
    cp env.example .env
    # Edit .env with your API keys and configuration
    ```

3.  **Run with Docker (Recommended)**:
    ```bash
    docker-compose up -d
    ```
    - Frontend: `http://localhost:3000`
    - Backend API: `http://localhost:8000`
    - API Docs: `http://localhost:8000/docs`

4.  **Local Development Setup**:
    - **Backend**: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
    - **Frontend**: `cd frontend && npm install && npm start`

---

## 🔌 API Endpoints (Quick Reference)

- **Auth**: `POST /auth/register`, `POST /auth/login`
- **Content**: `POST /content/process` (URLs), `POST /content/upload-audio`
- **Chat**: `POST /chat/message`, `POST /chat/agentic-message`
- **Learning**: `POST /chat/session/{id}/learning/flashcards`, `quiz`, `mindmap`
- **Database**: `POST /database/chat`, `POST /database/connections`

---

## 📚 Documentation

Detailed documentation is available in the `docs/` folder:
- [API Documentation](./docs/API.md)
- [Technology Stack](./docs/TECHNOLOGY_STACK.md)
- [Learning Modules Guide](./docs/LEARNING_MODULES_GUIDE.md)
- [Project Summary](./docs/PROJECT_SUMMARY.md)

---

**Version**: 1.0 | **Author**: AI Assistant Development Team
