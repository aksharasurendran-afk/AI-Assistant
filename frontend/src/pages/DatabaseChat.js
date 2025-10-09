import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { databaseAPI } from '../services/api';
import { Send, MessageSquare, Trash2, ArrowLeft, Database, MessageCircle } from 'lucide-react';

function DatabaseChat() {
  const { connectionId, chatId: urlChatId } = useParams();
  const navigate = useNavigate();
  const [connection, setConnection] = useState(null);
  const [chatId, setChatId] = useState(urlChatId);
  const [messages, setMessages] = useState([]);
  const [newMessage, setNewMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState(null);
  const messagesEndRef = useRef(null);

  const loadData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Load connection details
      const connectionResponse = await databaseAPI.getConnection(connectionId);
      setConnection(connectionResponse.data);
      
      // If urlChatId is provided, load chat messages; otherwise, create a new chat
      if (urlChatId) {
        setChatId(urlChatId);
        const messagesResponse = await databaseAPI.getChatMessages(urlChatId);
        setMessages(messagesResponse.data || []);
      } else {
        // Create a new chat session for this connection
        try {
          const newChatResponse = await databaseAPI.createChat(connectionId, {
            title: `Database Chat - ${connectionResponse.data.name}`
          });
          
          const newChatId = newChatResponse.data.id;
          setChatId(newChatId);
          
          // Update URL to include the new chat ID
          window.history.replaceState(null, '', `/database/${connectionId}/chat/${newChatId}`);
          
          // Set empty messages for new chat
          setMessages([]);
        } catch (createChatError) {
          console.error('Error creating chat:', createChatError);
          setError('Failed to create new chat session.');
        }
      }
    } catch (err) {
      console.error('Error loading data:', err);
      setError('Failed to load chat data. Please check your connection.');
    } finally {
      setLoading(false);
    }
  }, [connectionId, urlChatId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };


  const handleSendMessage = async (e) => {
    e.preventDefault();
    if (!newMessage.trim() || sending) return;

    const messageText = newMessage.trim();
    setNewMessage('');

    // Add user message to UI immediately
    const userMessage = {
      id: `temp-${Date.now()}`, // temporary ID
      user_message: messageText,
      ai_response: 'Processing your query...',
      sql_query: null,
      query_result: null,
      created_at: new Date().toISOString(),
      isLoading: true
    };
    setMessages(prev => [...prev, userMessage]);

    try {
      setSending(true);
      setError(null);
      
      // Send message to API
      const response = await databaseAPI.sendQuery({
        chat_id: parseInt(chatId),
        user_message: messageText
      });
      
      // Replace temporary message with real response
      setMessages(prev => 
        prev.map(msg => 
          msg.id === userMessage.id 
            ? { 
                id: response.data.message_id,
                user_message: response.data.user_message,
                sql_query: response.data.sql_query,
                query_result: response.data.query_result,
                ai_response: response.data.ai_response,
                created_at: new Date().toISOString(),
                isLoading: false
              }
            : msg
        )
      );
    } catch (err) {
      console.error('Error sending message:', err);
      const errorMessage = err.response?.data?.detail || 'Failed to send message. Please try again.';
      setError(errorMessage);
      
      // Update the temporary message to show error
      setMessages(prev => 
        prev.map(msg => 
          msg.id === userMessage.id
            ? { 
                ...msg,
                ai_response: `Error: ${errorMessage}`,
                isLoading: false,
                hasError: true
              }
            : msg
        )
      );
    } finally {
      setSending(false);
    }
  };

  const formatQueryResult = (resultString) => {
    if (!resultString || resultString === 'null') return null;
    
    try {
      const result = JSON.parse(resultString);
      if (Array.isArray(result) && result.length > 0) {
        return result;
      }
      return null;
    } catch (e) {
      return null;
    }
  };

  const renderTable = (data) => {
    if (!Array.isArray(data) || data.length === 0) return null;
    
    const columns = Object.keys(data[0]);
    
    return (
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="bg-gray-100">
              {columns.map(col => (
                <th key={col} className="px-3 py-2 text-left font-medium text-gray-700 border">
                  {col}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, idx) => (
              <tr key={idx} className={idx % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                {columns.map(col => (
                  <td key={col} className="px-3 py-2 border text-gray-900">
                    {row[col]?.toString() || ''}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="h-screen flex flex-col">
      {/* Header */}
      <div className="bg-white border-b px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <button
              onClick={() => navigate('/database')}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              title="Back to Database Connections"
            >
              <ArrowLeft className="h-5 w-5" />
            </button>
            <div className="flex items-center space-x-2">
              <Database className="h-6 w-6 text-blue-600" />
              <div>
                <h1 className="text-xl font-semibold text-gray-900">
                  {connection?.name || 'Database Chat'}
                </h1>
                <p className="text-sm text-gray-500">
                  {connection ? `${connection.database_type} • ${connection.host}:${connection.port}` : 'Loading...'}
                </p>
              </div>
            </div>
          </div>
          
          <div className="flex items-center space-x-3">
            <button
              onClick={() => navigate('/chat')}
              className="flex items-center space-x-2 px-3 py-2 text-sm bg-blue-50 text-blue-700 hover:bg-blue-100 rounded-lg transition-colors"
              title="Go to Chat Section"
            >
              <MessageCircle className="h-4 w-4" />
              <span>View All Chats</span>
            </button>
            <button
              onClick={() => {
                if (window.confirm('Are you sure you want to delete this chat?')) {
                  // TODO: Implement delete chat functionality
                  navigate('/database');
                }
              }}
              className="p-2 text-red-600 hover:bg-red-50 rounded-lg transition-colors"
            >
              <Trash2 className="h-5 w-5" />
            </button>
          </div>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="mx-6 mt-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded-lg">
          {error}
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-6 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center py-12">
            <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              Start a database conversation
            </h3>
            <p className="text-gray-500">
              Ask questions about your database in natural language.<br />
              For example: "Show me all users" or "What are the top 5 products by sales?"
            </p>
          </div>
        ) : (
          messages.map((message) => (
            <div key={message.id} className="space-y-4">
              {/* User Message */}
              <div className="flex justify-end">
                <div className="max-w-3xl px-4 py-2 rounded-lg bg-primary-600 text-white">
                  <div className="whitespace-pre-wrap">{message.user_message}</div>
                  <p className="text-xs mt-1 text-primary-100">
                    {message.created_at ? new Date(message.created_at).toLocaleTimeString() : 'Unknown time'}
                  </p>
                </div>
              </div>
              
              {/* Assistant Response */}
              <div className="flex justify-start">
                <div className="max-w-4xl px-4 py-2 rounded-lg bg-gray-100 text-gray-900">
                  {message.isLoading ? (
                    <div className="flex items-center space-x-2">
                      <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                      <span className="text-gray-600">{message.ai_response}</span>
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {/* AI Response */}
                      <div className={`whitespace-pre-wrap ${message.hasError ? 'text-red-600' : 'text-gray-800'}`}>
                        {message.ai_response}
                      </div>
                      
                      {/* SQL Query (if available and not error) */}
                      {message.sql_query && !message.hasError && (
                        <div className="bg-gray-800 text-green-400 p-3 rounded text-sm">
                          <div className="flex items-center space-x-2 mb-2">
                            <span className="text-yellow-400 font-semibold">SQL Query:</span>
                          </div>
                          <pre className="overflow-x-auto whitespace-pre-wrap">{message.sql_query}</pre>
                        </div>
                      )}
                      
                      {/* Query Results Table */}
                      {!message.hasError && formatQueryResult(message.query_result) && (
                        <div className="bg-blue-50 p-3 rounded border">
                          <div className="flex items-center space-x-2 mb-2">
                            <span className="text-blue-800 font-semibold">Query Results:</span>
                          </div>
                          {renderTable(formatQueryResult(message.query_result))}
                        </div>
                      )}
                      
                      <p className="text-xs text-gray-500">
                        {message.created_at ? new Date(message.created_at).toLocaleTimeString() : 'Unknown time'}
                      </p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Message Input */}
      <div className="bg-white border-t px-6 py-4">
        <form onSubmit={handleSendMessage} className="flex space-x-4">
          <input
            type="text"
            value={newMessage}
            onChange={(e) => setNewMessage(e.target.value)}
            placeholder="Ask a question about your database... (e.g., 'Show me all users', 'What are the top 10 products?')"
            className="input-field flex-1"
            disabled={sending}
          />
          <button
            type="submit"
            disabled={!newMessage.trim() || sending}
            className="btn-primary flex items-center space-x-2 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            <span>{sending ? 'Sending...' : 'Send'}</span>
          </button>
        </form>
        
        <div className="mt-2 text-xs text-gray-500 text-center">
          💡 Tip: Be specific in your questions for better results. The AI will generate SQL queries to answer your questions.
        </div>
      </div>
    </div>
  );
}

export default DatabaseChat;