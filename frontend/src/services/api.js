import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add auth token to requests
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('access_token');
      // Only redirect if not already on login page
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  register: (userData) => api.post('/auth/register', userData),
  login: (credentials) => api.post('/auth/login', credentials),
  getMe: () => api.get('/auth/me'),
};

// Content API
export const contentAPI = {
  processUrl: (urlData) => api.post('/content/process', urlData),
  ingestUrl: (urlData) => api.post('/content/ingest-url', urlData),
  uploadAudio: (formData) => api.post('/content/upload-audio', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  }),
  submitManualTranscript: (transcriptData) => api.post('/content/manual-transcript', transcriptData),
  getContent: () => api.get('/content/'),
  getContentById: (id) => api.get(`/content/${id}`),
  getTranscript: (id) => api.get(`/content/${id}/transcript`),
  getSummary: (id) => api.post(`/content/${id}/summary`),
  getSummaryByUrl: (url) => api.get(`/content/get-summary`, { params: { url } }),
  deleteContent: (id) => api.delete(`/content/${id}`),
};

// Chat API
export const chatAPI = {
  createSession: (sessionData) => api.post('/chat/session', sessionData),
  getSessions: () => api.get('/chat/sessions'),
  getSession: (id) => api.get(`/chat/session/${id}`),
  getMessages: (sessionId) => api.get(`/chat/session/${sessionId}/messages`),
  sendMessage: (messageData) => api.post('/chat/message', messageData),
  sendAgenticMessage: (messageData) => api.post('/chat/agentic-message', messageData),
  generateSummary: (sessionId) => api.post(`/chat/session/${sessionId}/summary`),
  deleteSession: (id) => api.delete(`/chat/session/${id}`),
  // Learning Tools
  generateFlashcards: (sessionId, count = 10) => api.post(`/chat/session/${sessionId}/learning/flashcards?count=${count}`),
  generateQuiz: (sessionId, questionCount = 5) => api.post(`/chat/session/${sessionId}/learning/quiz?question_count=${questionCount}`),
  generateMindMap: (sessionId) => api.post(`/chat/session/${sessionId}/learning/mindmap`),
  generateComparison: (sessionId) => api.post(`/chat/session/${sessionId}/learning/compare`),
};

// Database API
export const databaseAPI = {
  // Database Connections
  createConnection: (connectionData) => api.post('/database/connections', connectionData),
  createConnectionFromUrl: (connectionData) => api.post('/database/connections/from-url', connectionData),
  getConnections: () => api.get('/database/connections'),
  getConnection: (id) => api.get(`/database/connections/${id}`),
  updateConnection: (id, connectionData) => api.put(`/database/connections/${id}`, connectionData),
  deleteConnection: (id) => api.delete(`/database/connections/${id}`),
  
  // Database Chats
  createChat: (connectionId, chatData) => api.post(`/database/connections/${connectionId}/chats`, chatData),
  getChats: (connectionId) => api.get(`/database/connections/${connectionId}/chats`),
  getChatMessages: (chatId) => api.get(`/database/chats/${chatId}/messages`),
  deleteChat: (chatId) => api.delete(`/database/chats/${chatId}`),
  sendQuery: (queryData) => api.post('/database/query', queryData),
};

export default api;

