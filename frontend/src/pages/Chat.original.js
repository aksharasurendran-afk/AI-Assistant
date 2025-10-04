import React, { useState, useEffect, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { chatAPI, contentAPI } from '../services/api';
import { Send, Plus, MessageSquare, FileText, Trash2, ArrowLeft } from 'lucide-react';
import toast from 'react-hot-toast';

const Chat = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState('ollama');
  const [selectedModel, setSelectedModel] = useState('');
  const messagesEndRef = useRef(null);
  const queryClient = useQueryClient();

  const { data: sessions } = useQuery(
    'sessions',
    () => chatAPI.getSessions().then(res => res.data)
  );

  const { data: content } = useQuery(
    'content',
    () => contentAPI.getContent().then(res => res.data)
  );

  const { data: messages, isLoading: messagesLoading } = useQuery(
    ['messages', sessionId],
    () => chatAPI.getMessages(sessionId).then(res => res.data),
    { enabled: !!sessionId }
  );

  const sendMessageMutation = useMutation(
    (messageData) => chatAPI.sendMessage(messageData),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['messages', sessionId]);
        setMessage('');
      },
      onError: (error) => {
        toast.error(error.response?.data?.detail || 'Error sending message');
      }
    }
  );

  const deleteSessionMutation = useMutation(
    (id) => chatAPI.deleteSession(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('sessions');
        navigate('/chat');
        toast.success('Chat session deleted');
      },
      onError: (error) => {
        toast.error(error.response?.data?.detail || 'Error deleting session');
      }
    }
  );

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!message.trim() || sending) return;

    setSending(true);
    try {
      const messageData = {
        message: message.trim(),
        session_id: parseInt(sessionId),
        provider: selectedProvider
      };
      
      if (selectedProvider === 'openrouter' && selectedModel) {
        messageData.model = selectedModel;
      }
      
      await sendMessageMutation.mutateAsync(messageData);
    } finally {
      setSending(false);
    }
  };

  const handleDeleteSession = () => {
    if (window.confirm('Are you sure you want to delete this chat session?')) {
      deleteSessionMutation.mutate(parseInt(sessionId));
    }
  };

  const currentSession = sessions?.find(s => s.id === parseInt(sessionId));

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <div className="bg-white border-b px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button
              onClick={() => navigate('/chat')}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <ArrowLeft className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-xl font-semibold text-gray-900">
                {currentSession?.title || `Chat ${sessionId}`}
              </h1>
              <p className="text-sm text-gray-500">
                {currentSession?.content_ids?.length || 0} content items
              </p>
            </div>
          </div>
          <button
            onClick={handleDeleteSession}
            className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
          >
            <Trash2 className="h-5 w-5" />
          </button>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messagesLoading ? (
          <div className="flex items-center justify-center h-32">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        ) : messages && messages.length > 0 ? (
          messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-3xl px-4 py-2 rounded-lg ${
                  msg.role === 'user'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-900'
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>
                <p className={`text-xs mt-1 ${
                  msg.role === 'user' ? 'text-primary-100' : 'text-gray-500'
                }`}>
                  {new Date(msg.created_at).toLocaleTimeString()}
                </p>
              </div>
            </div>
          ))
        ) : (
          <div className="text-center py-12">
            <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Start a conversation
            </h3>
            <p className="text-gray-500">
              Ask questions about your uploaded content
            </p>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Message Input */}
      <div className="bg-white border-t px-6 py-4">
        {/* Model Selection */}
        <div className="mb-4 flex space-x-4">
          <div className="flex-1">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              AI Provider
            </label>
            <select
              value={selectedProvider}
              onChange={(e) => setSelectedProvider(e.target.value)}
              className="input-field"
            >
              <option value="ollama">Ollama (Local)</option>
              <option value="openrouter">OpenRouter</option>
            </select>
          </div>
          {selectedProvider === 'openrouter' && (
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Model
              </label>
              <select
                value={selectedModel}
                onChange={(e) => setSelectedModel(e.target.value)}
                className="input-field"
              >
                <option value="">Select model...</option>
                <option value="openai/gpt-4o">GPT-4o</option>
                <option value="openai/gpt-4o-mini">GPT-4o Mini</option>
                <option value="anthropic/claude-3.5-sonnet">Claude 3.5 Sonnet</option>
                <option value="meta-llama/llama-3.1-8b-instruct">Llama 3.1 8B</option>
                <option value="google/gemini-pro">Gemini Pro</option>
              </select>
            </div>
          )}
        </div>
        
        <form onSubmit={handleSendMessage} className="flex space-x-4">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Ask a question about your content..."
            className="input-field flex-1"
            disabled={sending}
          />
          <button
            type="submit"
            disabled={!message.trim() || sending || (selectedProvider === 'openrouter' && !selectedModel)}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            <span>{sending ? 'Sending...' : 'Send'}</span>
          </button>
        </form>
      </div>
    </div>
  );
};

export default Chat;

