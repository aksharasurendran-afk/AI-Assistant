# AI Assistant - API Documentation

## Overview

The AI Assistant API provides endpoints for user authentication, content processing, and chat functionality. The API is built with FastAPI and provides automatic OpenAPI documentation.

## Base URL

- **Development**: `http://localhost:8100`
- **Production**: `https://your-domain.com`

## Authentication

The API uses JWT (JSON Web Tokens) for authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-jwt-token>
```

## API Endpoints

### Authentication

#### Register User

```http
POST /auth/register
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "username": "username",
  "password": "password123"
}
```

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "username",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Login User

```http
POST /auth/login
```

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer"
}
```

#### Get Current User

```http
GET /auth/me
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "username": "username",
  "is_active": true,
  "created_at": "2024-01-01T00:00:00Z"
}
```

### Content Management

#### Process URL

```http
POST /content/process
```

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "url": "https://www.youtube.com/watch?v=example",
  "content_type": "youtube"
}
```

**Response:**
```json
{
  "id": 1,
  "user_id": 1,
  "url": "https://www.youtube.com/watch?v=example",
  "content_type": "youtube",
  "title": "Video Title",
  "description": "Video description",
  "transcript": "Video transcript with timestamps...",
  "metadata": {
    "duration": 300,
    "author": "Channel Name",
    "views": 1000
  },
  "vector_id": "uuid-string",
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Get User Content

```http
GET /content/
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": 1,
    "user_id": 1,
    "url": "https://example.com",
    "content_type": "website",
    "title": "Website Title",
    "description": "Website description",
    "transcript": "Website content...",
    "metadata": {...},
    "vector_id": "uuid-string",
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

#### Get Content by ID

```http
GET /content/{content_id}
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": 1,
  "user_id": 1,
  "url": "https://example.com",
  "content_type": "website",
  "title": "Website Title",
  "description": "Website description",
  "transcript": "Website content...",
  "metadata": {...},
  "vector_id": "uuid-string",
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Delete Content

```http
DELETE /content/{content_id}
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Content deleted successfully"
}
```

### Chat Management

#### Create Chat Session

```http
POST /chat/session
```

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "title": "My Chat Session",
  "content_ids": [1, 2, 3]
}
```

**Response:**
```json
{
  "id": 1,
  "user_id": 1,
  "title": "My Chat Session",
  "content_ids": [1, 2, 3],
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Get Chat Sessions

```http
GET /chat/sessions
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": 1,
    "user_id": 1,
    "title": "My Chat Session",
    "content_ids": [1, 2, 3],
    "created_at": "2024-01-01T00:00:00Z"
  }
]
```

#### Get Chat Session

```http
GET /chat/session/{session_id}
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "id": 1,
  "user_id": 1,
  "title": "My Chat Session",
  "content_ids": [1, 2, 3],
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### Get Chat Messages

```http
GET /chat/session/{session_id}/messages
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
[
  {
    "id": 1,
    "session_id": 1,
    "role": "user",
    "content": "What is this video about?",
    "created_at": "2024-01-01T00:00:00Z"
  },
  {
    "id": 2,
    "session_id": 1,
    "role": "assistant",
    "content": "This video discusses...",
    "created_at": "2024-01-01T00:01:00Z"
  }
]
```

#### Send Message (provider/model switching)

```http
POST /chat/message
```

**Headers:**
```
Authorization: Bearer <token>
```

**Request Body:**
```json
{
  "message": "What is this video about?",
  "session_id": 1,
  "provider": "openrouter", 
  "model": "openai/gpt-4o"
}
```

**Response:**
```json
{
  "id": 2,
  "session_id": 1,
  "role": "assistant",
  "content": "This video discusses...",
  "created_at": "2024-01-01T00:01:00Z"
}
```

#### Generate Summary

```http
POST /chat/session/{session_id}/summary
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "summary": "This session contains content about..."
}
```

#### Delete Chat Session

```http
DELETE /chat/session/{session_id}
```

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Chat session deleted successfully"
}
```

## Error Responses

### 400 Bad Request

```json
{
  "detail": "Error message describing the issue"
}
```

### 401 Unauthorized

```json
{
  "detail": "Could not validate credentials"
}
```

### 404 Not Found

```json
{
  "detail": "Resource not found"
}
```

### 422 Validation Error

```json
{
  "detail": [
    {
      "loc": ["body", "field_name"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

## Content Types Supported

### YouTube Videos

- **URL Format**: `https://www.youtube.com/watch?v=VIDEO_ID`
- **Processing**: Extracts transcript with timestamps; falls back to local Whisper transcription when captions are unavailable.
- **Metadata**: Title, description, duration, author, views, publish date

### Audio Files

- **Supported Formats**: MP3, WAV, M4A, AAC, OGG, FLAC
- **Processing**: Downloads and transcribes audio using local Whisper.
- **Metadata**: Duration, file size

### Websites

- **URL Format**: Any valid HTTP/HTTPS URL
- **Processing**: Extracts text content, removes scripts/styles
- **Metadata**: URL, content length, status code

## Rate Limiting

- **Authentication**: 5 requests per minute per IP
- **Content Processing**: 10 requests per minute per user
- **Chat Messages**: 30 requests per minute per user

## WebSocket Support

For real-time chat functionality, WebSocket endpoints are available:

```javascript
const ws = new WebSocket('ws://localhost:8000/ws/chat/{session_id}');
```

## SDK Examples

### Python

```python
import requests

# Authentication
response = requests.post('http://localhost:8000/auth/login', json={
    'email': 'user@example.com',
    'password': 'password123'
})
token = response.json()['access_token']

# Process URL
headers = {'Authorization': f'Bearer {token}'}
response = requests.post('http://localhost:8000/content/process', 
                        json={'url': 'https://example.com'}, 
                        headers=headers)
```

### JavaScript

```javascript
// Authentication
const response = await fetch('http://localhost:8000/auth/login', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    email: 'user@example.com',
    password: 'password123'
  })
});
const { access_token } = await response.json();

// Process URL
const contentResponse = await fetch('http://localhost:8000/content/process', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${access_token}`
  },
  body: JSON.stringify({ url: 'https://example.com' })
});
```

## Interactive Documentation

Visit `http://localhost:8000/docs` for interactive API documentation with Swagger UI, or `http://localhost:8000/redoc` for ReDoc documentation.





