import React, { useState, useEffect, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { chatAPI, contentAPI } from '../services/api';
import { Send, MessageSquare, Trash2, ArrowLeft } from 'lucide-react';
import toast from 'react-hot-toast';
import { extractErrorMessage } from '../utils/errorHandler';
import { processMessageContent, extractWebSources } from '../utils/messageUtils';
import LearningTools from '../components/LearningTools';

// Error boundary component
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Chat component error:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="p-6 text-center">
          <h2 className="text-xl font-semibold text-red-600 mb-4">Something went wrong</h2>
          <p className="text-gray-600 mb-4">Error: {this.state.error?.message}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="btn-primary"
          >
            Reload Page
          </button>
        </div>
      );
    }

    return this.props.children;
  }
}

const Chat = () => {
  const { sessionId } = useParams();
  const navigate = useNavigate();
  const [message, setMessage] = useState('');
  const [sending, setSending] = useState(false);
  const [selectedProvider, setSelectedProvider] = useState('openrouter');
  const [selectedModel, setSelectedModel] = useState('openai/gpt-4o-mini');
  const [isAgentMode, setIsAgentMode] = useState(false);
  const messagesEndRef = useRef(null);
  const queryClient = useQueryClient();

  // Add logging to track data
  const { data: sessions, error: sessionsError } = useQuery(
    'sessions',
    () => {
      console.log('Fetching sessions...');
      return chatAPI.getSessions().then(res => {
        console.log('Sessions response:', res);
        return res.data;
      });
    },
    {
      onError: (error) => {
        console.error('Sessions error:', error);
      }
    }
  );

  const { error: contentError } = useQuery(
    'content',
    () => {
      console.log('Fetching content...');
      return contentAPI.getContent().then(res => {
        console.log('Content response:', res);
        return res.data;
      });
    },
    {
      onError: (error) => {
        console.error('Content error:', error);
      }
    }
  );

  const { data: messages, isLoading: messagesLoading, error: messagesError } = useQuery(
    ['messages', sessionId],
    () => {
      console.log('Fetching messages for session:', sessionId);
      return chatAPI.getMessages(sessionId).then(res => {
        console.log('Messages response:', res);
        return res.data;
      });
    },
    { 
      enabled: !!sessionId,
      onError: (error) => {
        console.error('Messages error:', error);
      }
    }
  );

  // Log any API errors
  useEffect(() => {
    if (sessionsError) {
      console.error('Sessions API Error:', sessionsError);
      toast.error('Failed to load sessions');
    }
    if (contentError) {
      console.error('Content API Error:', contentError);
      toast.error('Failed to load content');
    }
    if (messagesError) {
      console.error('Messages API Error:', messagesError);
      toast.error('Failed to load messages');
    }
  }, [sessionsError, contentError, messagesError]);

  const sendMessageMutation = useMutation(
    (messageData) => {
      // Use agentic endpoint when Agent Mode is enabled
      if (messageData.agent_mode) {
        // Remove agent_mode from data since agentic endpoint doesn't use it
        const { agent_mode, ...agenticData } = messageData;
        return chatAPI.sendAgenticMessage(agenticData);
      } else {
        return chatAPI.sendMessage(messageData);
      }
    },
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['messages', sessionId]);
        setMessage('');
      },
      onError: (error) => {
        const errorMessage = extractErrorMessage(error, 'Error sending message');
        toast.error(errorMessage);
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
        const errorMessage = extractErrorMessage(error, 'Error deleting session');
        toast.error(errorMessage);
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
        provider: selectedProvider,
        agent_mode: isAgentMode
      };
      
      if (selectedProvider === 'openrouter' && selectedModel) {
        messageData.model = selectedModel;
      }
      
      await sendMessageMutation.mutateAsync(messageData);
    } catch (error) {
      console.error('Send message error:', error);
    } finally {
      setSending(false);
    }
  };

  const handleDeleteSession = () => {
    if (window.confirm('Are you sure you want to delete this chat session?')) {
      deleteSessionMutation.mutate(parseInt(sessionId));
    }
  };

  // Safe data access with validation
  const currentSession = React.useMemo(() => {
    if (!sessions || !sessionId) return null;
    return sessions.find(s => s.id === parseInt(sessionId));
  }, [sessions, sessionId]);

  // Render with error handling
  const renderMessages = () => {
    try {
      if (messagesLoading) {
        return (
          <div className="flex items-center justify-center h-32">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
          </div>
        );
      }

      if (!messages || !Array.isArray(messages)) {
        return (
          <div className="text-center py-12">
            <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Start a conversation
            </h3>
            <p className="text-gray-500">
              Ask questions about your uploaded content
            </p>
          </div>
        );
      }

      if (messages.length === 0) {
        return (
          <div className="text-center py-12">
            <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Start a conversation
            </h3>
            <p className="text-gray-500">
              Ask questions about your uploaded content
            </p>
          </div>
        );
      }

      return messages.map((msg, index) => {
        if (!msg || !msg.id) {
          console.warn('Invalid message object:', msg);
          return null;
        }

        // Process message content for clickable links
        const processedContent = processMessageContent(msg.content);
        const { mainContent, sources } = extractWebSources(msg.content);

        return (
          <div
            key={msg.id || index}
            className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
          >
            <div
              className={`max-w-3xl px-4 py-2 rounded-lg ${
                msg.role === 'user'
                  ? 'bg-primary-600 text-white'
                  : 'bg-gray-100 text-gray-900'
              }`}
            >
              {/* Main message content */}
              <div 
                className="whitespace-pre-wrap message-content" 
                dangerouslySetInnerHTML={{ 
                  __html: sources.length > 0 ? processMessageContent(mainContent) : processedContent 
                }}
              />
              
              {/* Web sources section */}
              {sources.length > 0 && (
                <div className="mt-4 pt-3 border-t border-gray-200">
                  <div className="mb-3">
                    <strong className="text-gray-900 font-semibold">Web Sources:</strong>
                  </div>
                  <div className="space-y-1">
                    {sources.map((source, sourceIndex) => (
                      <div key={sourceIndex} className="text-sm">
                        <span className="font-medium text-gray-700 mr-2">{sourceIndex + 1}.</span>
                        <a 
                          href={source.url} 
                          target="_blank" 
                          rel="noopener noreferrer"
                          className="text-blue-600 hover:text-blue-800 hover:underline transition-colors duration-200"
                        >
                          {source.title}
                        </a>
                      </div>
                    ))}
                  </div>
                </div>
              )}
              
              <p className={`text-xs mt-1 ${
                msg.role === 'user' ? 'text-primary-100' : 'text-gray-500'
              }`}>
                {msg.created_at ? new Date(msg.created_at).toLocaleTimeString() : 'Unknown time'}
              </p>
            </div>
          </div>
        );
      });
    } catch (error) {
      console.error('Error rendering messages:', error);
      return (
        <div className="text-center py-12 text-red-600">
          <p>Error rendering messages: {error.message}</p>
        </div>
      );
    }
  };

  return (
    <ErrorBoundary>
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
                  {currentSession?.title || `Chat ${sessionId || 'Unknown'}`}
                </h1>
                <p className="text-sm text-gray-500">
                  {(currentSession?.content_ids?.length || 0)} content items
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

        {/* Learning Tools */}
        <div className="px-6">
          <LearningTools 
            sessionId={sessionId} 
            contentCount={currentSession?.content_ids?.length || 0}
          />
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-4">
          {renderMessages()}
          <div ref={messagesEndRef} />
        </div>

        {/* Message Input */}
        <div className="bg-white border-t px-6 py-4">
          {/* Model Selection and Agent Mode */}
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
                  <option value="openai/gpt-4o-mini">GPT-4o Mini</option>
                  <option value="meta-llama/llama-3.1-8b-instruct">Llama 3.1 8B</option>
                </select>
              </div>
            )}
            <div className="flex-1">
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Search Mode
              </label>
              <button
                type="button"
                onClick={() => setIsAgentMode(!isAgentMode)}
                className={`w-full px-4 py-2 rounded-lg border-2 transition-all ${
                  isAgentMode
                    ? 'border-blue-500 bg-blue-50 text-blue-700 font-medium'
                    : 'border-gray-300 bg-white text-gray-700 hover:border-gray-400'
                }`}
              >
                {isAgentMode ? '🔍 Agent Mode ON' : '💬 Chat Mode'}
              </button>
            </div>
          </div>
          
          <form onSubmit={handleSendMessage} className="flex space-x-4">
            <input
              type="text"
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder={isAgentMode ? "Search the web for information..." : "Ask a question about your content..."}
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
    </ErrorBoundary>
  );
};

export default Chat;