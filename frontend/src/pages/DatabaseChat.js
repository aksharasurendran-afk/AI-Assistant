import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { databaseAPI } from '../services/api';

function DatabaseChat() {
  const { connectionId, chatId: urlChatId } = useParams();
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

    try {
      setSending(true);
      setError(null);
      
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
                ...response,
                id: response.message_id,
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
          msg.id.toString().startsWith('temp-') 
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
      <div className="max-w-4xl mx-auto p-6">
        <div className="flex justify-center items-center h-64">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="mb-6">
        <h1 className="text-2xl font-bold mb-2">Database Chat</h1>
        {connection && (
          <div className="flex items-center space-x-4 text-sm text-gray-600">
            <span>Connected to: <strong>{connection.name}</strong></span>
            <span>•</span>
            <span>Type: <strong>{connection.database_type}</strong></span>
            <span>•</span>
            <span>Host: <strong>{connection.host}:{connection.port}</strong></span>
          </div>
        )}
      </div>

      {error && (
        <div className="mb-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded-lg">
          {error}
        </div>
      )}

      {/* Messages */}
      <div className="bg-white rounded-lg shadow-md mb-6 h-96 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 ? (
          <div className="text-center text-gray-500 mt-8">
            <div className="text-4xl mb-4">💬</div>
            <p className="text-lg mb-2">Start a conversation!</p>
            <p className="text-sm">
              Ask questions about your database in natural language.<br />
              For example: "Show me all users" or "What are the top 5 products by sales?"
            </p>
          </div>
        ) : (
          messages.map((message) => (
            <div key={message.id} className="space-y-3">
              {/* User Message */}
              <div className="flex justify-end">
                <div className="bg-blue-600 text-white p-3 rounded-lg max-w-lg">
                  <strong>You:</strong> {message.user_message}
                </div>
              </div>
              
              {/* Assistant Response */}
              <div className="flex justify-start">
                <div className="bg-gray-100 p-3 rounded-lg max-w-3xl w-full">
                  <div className="flex items-start space-x-2">
                    <div className="text-2xl">🤖</div>
                    <div className="flex-1">
                      {message.isLoading ? (
                        <div className="flex items-center space-x-2">
                          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
                          <span className="text-gray-600">{message.ai_response}</span>
                        </div>
                      ) : (
                        <div className="space-y-3">
                          {/* AI Response */}
                          <div className={`${message.hasError ? 'text-red-600' : 'text-gray-800'}`}>
                            <strong>Assistant:</strong> {message.ai_response}
                          </div>
                          
                          {/* SQL Query (if available and not error) */}
                          {message.sql_query && !message.hasError && (
                            <div className="bg-gray-800 text-green-400 p-3 rounded text-sm">
                              <strong className="text-yellow-400">SQL Query:</strong>
                              <pre className="mt-1 overflow-x-auto whitespace-pre-wrap">{message.sql_query}</pre>
                            </div>
                          )}
                          
                          {/* Query Results Table */}
                          {!message.hasError && formatQueryResult(message.query_result) && (
                            <div className="bg-blue-50 p-3 rounded border">
                              <strong className="text-blue-800 mb-2 block">Results:</strong>
                              {renderTable(formatQueryResult(message.query_result))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Message Input */}
      <form onSubmit={handleSendMessage} className="flex space-x-4">
        <input
          type="text"
          value={newMessage}
          onChange={(e) => setNewMessage(e.target.value)}
          placeholder="Ask a question about your database... (e.g., 'Show me all users', 'What are the top 10 products?')"
          className="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          disabled={sending}
        />
        <button
          type="submit"
          disabled={!newMessage.trim() || sending}
          className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed flex items-center space-x-2"
        >
          {sending ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
              <span>Sending...</span>
            </>
          ) : (
            <>
              <span>Send</span>
              <span>🚀</span>
            </>
          )}
        </button>
      </form>
      
      <div className="mt-4 text-xs text-gray-500 text-center">
        💡 Tip: Be specific in your questions for better results. The AI will generate SQL queries to answer your questions.
      </div>
    </div>
  );
}

export default DatabaseChat;