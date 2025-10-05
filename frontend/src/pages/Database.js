import React, { useState, useEffect } from 'react';
import { useQuery, useQueryClient } from 'react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { Database, Plus, Trash2, MessageSquare, Server, AlertCircle } from 'lucide-react';
import toast from 'react-hot-toast';
import { databaseAPI } from '../services/api';

const DatabasePage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [selectedDatabase, setSelectedDatabase] = useState(null);
  const [showConnectionForm, setShowConnectionForm] = useState(false);
  const [showChatModal, setShowChatModal] = useState(false);
  const [chatTitle, setChatTitle] = useState('');
  const [isConnecting, setIsConnecting] = useState(false);
  const [isCreatingChat, setIsCreatingChat] = useState(false);
  const queryClient = useQueryClient();

  // Form state for new database connection
  const [connectionForm, setConnectionForm] = useState({
    name: '',
    host: '',
    port: '',
    database_name: '',
    username: '',
    password: '',
    database_type: 'postgresql'
  });
  
  const [connectionUrlMode, setConnectionUrlMode] = useState(true);
  const [connectionUrl, setConnectionUrl] = useState('');

  // Fetch database connections from API
  const { data: databases, isLoading } = useQuery(
    'databases',
    async () => {
      const response = await databaseAPI.getConnections();
      return response.data;
    }
  );

  // Auto-select database based on URL parameter
  useEffect(() => {
    if (databases && id) {
      const databaseItem = databases.find(item => item.id === parseInt(id));
      if (databaseItem) {
        setSelectedDatabase(databaseItem);
      } else {
        navigate('/database', { replace: true });
        toast.error('Database connection not found');
      }
    }
  }, [databases, id, navigate]);

  const handleFormChange = (field, value) => {
    setConnectionForm(prev => ({
      ...prev,
      [field]: value
    }));
  };
  
  const parseConnectionUrl = (url) => {
    try {
      // Parse PostgreSQL connection URLs like postgresql://user:pass@host:port/database
      const urlObj = new URL(url);
      const protocol = urlObj.protocol.replace(':', '');
      
      let database_type = 'postgresql';
      if (protocol === 'mysql') {
        database_type = 'mysql';
      } else if (protocol === 'sqlite') {
        database_type = 'sqlite';
      } else if (protocol === 'postgres') {
        database_type = 'postgresql';
      }
      
      return {
        database_type,
        host: urlObj.hostname,
        port: urlObj.port || (database_type === 'mysql' ? '3306' : '5432'),
        database_name: urlObj.pathname.substring(1), // Remove leading slash
        username: urlObj.username,
        password: decodeURIComponent(urlObj.password || '')
      };
    } catch (error) {
      throw new Error('Invalid connection URL format');
    }
  };
  
  const handleConnectionUrlChange = (url) => {
    setConnectionUrl(url);
    if (url.trim()) {
      try {
        const parsed = parseConnectionUrl(url);
        setConnectionForm(prev => ({
          ...prev,
          ...parsed
        }));
        // Auto-update database type based on URL
        if (parsed.database_type) {
          setConnectionForm(prev => ({
            ...prev,
            database_type: parsed.database_type
          }));
        }
      } catch (error) {
        // Invalid URL, but don't show error yet - user might still be typing
      }
    }
  };

  const handleSubmitConnection = async (e) => {
    e.preventDefault();
    setIsConnecting(true);

    try {
      let connectionData;
      
      if (connectionUrlMode) {
        // Use URL-based connection
        connectionData = {
          name: connectionForm.name,
          connection_url: connectionUrl,
          database_type: connectionForm.database_type
        };
      } else {
        // Use manual entry (fallback to old method)
        connectionData = {
          ...connectionForm,
          port: parseInt(connectionForm.port)
        };
      }
      
      // Use the appropriate API endpoint
      if (connectionUrlMode) {
        await databaseAPI.createConnectionFromUrl(connectionData);
      } else {
        await databaseAPI.createConnection(connectionData);
      }
      
      toast.success('Database connection added successfully!');
      setShowConnectionForm(false);
      setConnectionForm({
        name: '',
        host: '',
        port: '',
        database_name: '',
        username: '',
        password: '',
        database_type: 'postgresql'
      });
      setConnectionUrl('');
      setConnectionUrlMode(false);
      queryClient.invalidateQueries('databases');
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to connect to database. Please check your credentials.';
      toast.error(errorMessage);
    } finally {
      setIsConnecting(false);
    }
  };

  const handleDeleteDatabase = async (dbId) => {
    if (window.confirm('Are you sure you want to remove this database connection?')) {
      try {
        await databaseAPI.deleteConnection(dbId);
        toast.success('Database connection removed');
        queryClient.invalidateQueries('databases');
        if (selectedDatabase?.id === dbId) {
          setSelectedDatabase(null);
        }
      } catch (error) {
        const errorMessage = error.response?.data?.detail || 'Failed to remove database connection';
        toast.error(errorMessage);
      }
    }
  };

  const handleStartChat = (database) => {
    setSelectedDatabase(database);
    setChatTitle('');
    setShowChatModal(true);
  };

  const handleCreateChat = async () => {
    if (!selectedDatabase) return;
    
    setIsCreatingChat(true);
    try {
      const chatData = {
        title: chatTitle.trim() || undefined // Let backend generate name if empty
      };
      
      const response = await databaseAPI.createChat(selectedDatabase.id, chatData);
      const newChat = response.data;
      
      toast.success('Chat created successfully!');
      setShowChatModal(false);
      setChatTitle('');
      
      // Navigate to the new chat
      navigate(`/database/${selectedDatabase.id}/chat/${newChat.id}`);
      
      // Invalidate queries to refresh chat lists
      queryClient.invalidateQueries('databaseChats');
      queryClient.invalidateQueries('sessions'); // Also refresh main chat list
      
    } catch (error) {
      const errorMessage = error.response?.data?.detail || 'Failed to create chat';
      toast.error(errorMessage);
    } finally {
      setIsCreatingChat(false);
    }
  };

  const handleDatabaseSelect = (database) => {
    setSelectedDatabase(database);
    navigate(`/database/${database.id}`, { replace: true });
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Unknown';
    const date = new Date(dateString);
    if (isNaN(date.getTime())) return 'Invalid date';
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getDatabaseTypeIcon = (type) => {
    switch (type) {
      case 'postgresql':
        return <Database className="h-5 w-5 text-blue-600" />;
      case 'mysql':
        return <Database className="h-5 w-5 text-orange-600" />;
      case 'sqlite':
        return <Database className="h-5 w-5 text-green-600" />;
      default:
        return <Database className="h-5 w-5 text-gray-600" />;
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Database Connections</h1>
          <p className="mt-2 text-gray-600">
            Connect to your databases and chat with your data using natural language
          </p>
        </div>
        <button
          onClick={() => setShowConnectionForm(true)}
          className="btn-primary flex items-center space-x-2"
        >
          <Plus className="h-4 w-4" />
          <span>Add Database</span>
        </button>
      </div>

      {/* Connection Form Modal */}
      {showConnectionForm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-md w-full p-6">
            <h2 className="text-xl font-bold text-gray-900 mb-4">Add Database Connection</h2>
            
            {/* Connection Method Toggle */}
            <div className="flex bg-gray-100 rounded-lg p-1 mb-4">
              <button
                type="button"
                onClick={() => setConnectionUrlMode(false)}
                className={`flex-1 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  !connectionUrlMode 
                    ? 'bg-white text-gray-900 shadow-sm' 
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                Manual Entry
              </button>
              <button
                type="button"
                onClick={() => setConnectionUrlMode(true)}
                className={`flex-1 px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                  connectionUrlMode 
                    ? 'bg-white text-gray-900 shadow-sm' 
                    : 'text-gray-600 hover:text-gray-900'
                }`}
              >
                Connection URL
              </button>
            </div>
            
            <form onSubmit={handleSubmitConnection} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Connection Name *
                </label>
                <input
                  type="text"
                  value={connectionForm.name}
                  onChange={(e) => handleFormChange('name', e.target.value)}
                  className="input-field"
                  placeholder="My Production DB"
                  required
                />
              </div>
              
              {connectionUrlMode ? (
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Connection URL *
                  </label>
                  <input
                    type="text"
                    value={connectionUrl}
                    onChange={(e) => handleConnectionUrlChange(e.target.value)}
                    className="input-field font-mono text-sm"
                    placeholder="postgresql://user:password@host:port/database"
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Examples:<br/>
                    • <strong>Neon:</strong> postgresql://neondb_owner:password@ep-xxx-pooler.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require<br/>
                    • <strong>Supabase:</strong> postgresql://postgres.abc123:password@aws-0-us-west-1.pooler.supabase.com:6543/postgres<br/>
                    • <strong>PostgreSQL:</strong> postgresql://user:password@localhost:5432/mydb<br/>
                    • <strong>MySQL:</strong> mysql://user:password@localhost:3306/mydb
                  </p>
                </div>
              ) : (
                <>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Database Type
                    </label>
                    <select
                      value={connectionForm.database_type}
                      onChange={(e) => handleFormChange('database_type', e.target.value)}
                      className="input-field"
                    >
                      <option value="postgresql">PostgreSQL</option>
                      <option value="mysql">MySQL</option>
                      <option value="sqlite">SQLite</option>
                    </select>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Host *
                      </label>
                      <input
                        type="text"
                        value={connectionForm.host}
                        onChange={(e) => handleFormChange('host', e.target.value)}
                        className="input-field"
                        placeholder="localhost"
                        required
                      />
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-1">
                        Port *
                      </label>
                      <input
                        type="number"
                        value={connectionForm.port}
                        onChange={(e) => handleFormChange('port', e.target.value)}
                        className="input-field"
                        placeholder="5432"
                        required
                      />
                    </div>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Database Name *
                    </label>
                    <input
                      type="text"
                      value={connectionForm.database_name}
                      onChange={(e) => handleFormChange('database_name', e.target.value)}
                      className="input-field"
                      placeholder="postgres"
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Username *
                    </label>
                    <input
                      type="text"
                      value={connectionForm.username}
                      onChange={(e) => handleFormChange('username', e.target.value)}
                      className="input-field"
                      placeholder="postgres"
                      required
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Password *
                    </label>
                    <input
                      type="password"
                      value={connectionForm.password}
                      onChange={(e) => handleFormChange('password', e.target.value)}
                      className="input-field"
                      placeholder="••••••••"
                      required
                    />
                  </div>
                </>
              )}

              <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-3">
                <div className="flex items-start space-x-2">
                  <AlertCircle className="h-5 w-5 text-yellow-600 mt-0.5 flex-shrink-0" />
                  <div className="text-sm text-yellow-800">
                    <p className="font-medium">Security Notice</p>
                    <p className="mt-1">Your database credentials are encrypted and stored securely. We recommend using read-only database users for safety.</p>
                  </div>
                </div>
              </div>

              <div className="flex justify-end space-x-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowConnectionForm(false)}
                  className="btn-secondary"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isConnecting}
                  className="btn-primary"
                >
                  {isConnecting ? 'Testing Connection...' : 'Connect Database'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {databases && databases.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Database List */}
          <div className="lg:col-span-1">
            <div className="card p-4">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                Connected Databases ({databases.length})
              </h2>
              <div className="space-y-2">
                {databases.map((db) => (
                  <div
                    key={db.id}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      selectedDatabase?.id === db.id
                        ? 'bg-primary-100 border border-primary-300'
                        : 'bg-gray-50 hover:bg-gray-100'
                    }`}
                    onClick={() => handleDatabaseSelect(db)}
                  >
                    <div className="flex items-start space-x-3">
                      {getDatabaseTypeIcon(db.database_type)}
                      <div className="flex-1 min-w-0">
                        <h3 className="text-sm font-medium text-gray-900 truncate">
                          {db.name}
                        </h3>
                        <p className="text-xs text-gray-500 mt-1">
                          {db.database_type} • {db.host}
                        </p>
                        <p className="text-xs text-gray-400">
                          {formatDate(db.created_at)}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Database Details */}
          <div className="lg:col-span-2">
            {selectedDatabase ? (
              <div className="card p-6">
                <div className="flex justify-between items-start mb-6">
                  <div className="flex items-start space-x-3">
                    {getDatabaseTypeIcon(selectedDatabase.database_type)}
                    <div>
                      <h2 className="text-xl font-semibold text-gray-900">
                        {selectedDatabase.name}
                      </h2>
                      <p className="text-sm text-gray-500 mt-1">
                        {selectedDatabase.database_type} • {selectedDatabase.host}:{selectedDatabase.port}
                      </p>
                    </div>
                  </div>
                  <div className="flex space-x-3">
                    <button
                      onClick={() => handleStartChat(selectedDatabase)}
                      className="btn-primary flex items-center space-x-2"
                    >
                      <MessageSquare className="h-4 w-4" />
                      <span>Start Chat</span>
                    </button>
                    <button
                      onClick={() => handleDeleteDatabase(selectedDatabase.id)}
                      className="btn-secondary flex items-center space-x-2 text-red-600 hover:text-red-700 hover:bg-red-50"
                    >
                      <Trash2 className="h-4 w-4" />
                      <span>Remove</span>
                    </button>
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-4 mb-6">
                  <div className="bg-gray-50 p-4 rounded-lg">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Connection Details</h3>
                    <div className="space-y-1 text-sm text-gray-600">
                      <p><strong>Database:</strong> {selectedDatabase.database_name}</p>
                      <p><strong>Username:</strong> {selectedDatabase.username}</p>
                      <p><strong>Type:</strong> {selectedDatabase.database_type}</p>
                      <p><strong>Connected:</strong> {formatDate(selectedDatabase.created_at)}</p>
                    </div>
                  </div>
                  <div className="bg-gray-50 p-4 rounded-lg">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Usage Stats</h3>
                    <div className="space-y-1 text-sm text-gray-600">
                      <p><strong>Queries:</strong> {selectedDatabase.query_count || 0}</p>
                      <p><strong>Last Used:</strong> {selectedDatabase.last_used ? formatDate(selectedDatabase.last_used) : 'Never'}</p>
                      <p><strong>Status:</strong> <span className="text-green-600">Connected</span></p>
                    </div>
                  </div>
                </div>

                <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                  <h3 className="text-sm font-medium text-blue-900 mb-2">How to Use</h3>
                  <ul className="text-sm text-blue-800 space-y-1">
                    <li>• Click "Start Chat" to begin querying your database with natural language</li>
                    <li>• Ask questions like "Show me all customers from last month"</li>
                    <li>• The AI will convert your questions to SQL and execute them safely</li>
                    <li>• All conversations and results are saved for future reference</li>
                  </ul>
                </div>
              </div>
            ) : (
              <div className="card p-6">
                <div className="text-center py-12">
                  <Database className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-gray-900 mb-2">
                    Select a database to view details
                  </h3>
                  <p className="text-gray-500">
                    Choose a database connection from the list to see its details and start chatting
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="card p-12">
          <div className="text-center">
            <Server className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              No database connections yet
            </h3>
            <p className="text-gray-500 mb-6">
              Connect your first database to start chatting with your data using natural language queries
            </p>
            <button
              onClick={() => setShowConnectionForm(true)}
              className="btn-primary flex items-center space-x-2 mx-auto"
            >
              <Plus className="h-4 w-4" />
              <span>Add Database Connection</span>
            </button>
          </div>
        </div>
      )}

      {/* Chat Naming Modal */}
      {showChatModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 w-full max-w-md mx-4">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">
              Create New Chat
            </h3>
            <p className="text-sm text-gray-600 mb-4">
              {selectedDatabase && `Creating chat for ${selectedDatabase.name}`}
            </p>
            
            <div className="mb-6">
              <label htmlFor="chatTitle" className="block text-sm font-medium text-gray-700 mb-2">
                Chat Name (Optional)
              </label>
              <input
                type="text"
                id="chatTitle"
                value={chatTitle}
                onChange={(e) => setChatTitle(e.target.value)}
                placeholder="Enter a name for this chat or leave blank for auto-generated name"
                className="input-field w-full"
                disabled={isCreatingChat}
              />
              <p className="text-xs text-gray-500 mt-1">
                If left blank, a name will be generated based on your first query
              </p>
            </div>

            <div className="flex space-x-3">
              <button
                onClick={() => setShowChatModal(false)}
                className="btn-secondary flex-1"
                disabled={isCreatingChat}
              >
                Cancel
              </button>
              <button
                onClick={handleCreateChat}
                className="btn-primary flex-1 flex items-center justify-center space-x-2"
                disabled={isCreatingChat}
              >
                {isCreatingChat ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
                    <span>Creating...</span>
                  </>
                ) : (
                  <>
                    <MessageSquare className="h-4 w-4" />
                    <span>Start Chat</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DatabasePage;