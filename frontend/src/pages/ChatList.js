import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useNavigate } from 'react-router-dom';
import { chatAPI, contentAPI, databaseAPI } from '../services/api';
import { Plus, MessageSquare, Trash2, Clock, FileText, Database } from 'lucide-react';
import toast from 'react-hot-toast';
import { extractErrorMessage } from '../utils/errorHandler';

const ChatList = () => {
  const navigate = useNavigate();
  const [showNewSessionModal, setShowNewSessionModal] = useState(false);
  const [newSessionTitle, setNewSessionTitle] = useState('');
  const [selectedContentIds, setSelectedContentIds] = useState([]);
  const queryClient = useQueryClient();

  const { data: sessions, isLoading: sessionsLoading } = useQuery(
    'sessions',
    () => chatAPI.getSessions().then(res => res.data)
  );

  const { data: content, isLoading: contentLoading } = useQuery(
    'content',
    () => contentAPI.getContent().then(res => res.data)
  );

  // Fetch database connections and their chats
  const { data: databases } = useQuery(
    'databases',
    () => databaseAPI.getConnections().then(res => res.data)
  );

  // Fetch database chats for each connection
  const { data: databaseChats, isLoading: databaseChatsLoading } = useQuery(
    ['databaseChats', databases],
    async () => {
      if (!databases || databases.length === 0) return [];
      
      const allChats = [];
      for (const db of databases) {
        try {
          const response = await databaseAPI.getChats(db.id);
          const chats = response.data.map(chat => ({
            ...chat,
            connection: db,
            type: 'database'
          }));
          allChats.push(...chats);
        } catch (error) {
          console.error(`Error fetching chats for database ${db.id}:`, error);
        }
      }
      return allChats;
    },
    { enabled: !!databases }
  );

  const createSessionMutation = useMutation(
    (sessionData) => chatAPI.createSession(sessionData),
    {
      onSuccess: (newSession) => {
        queryClient.invalidateQueries('sessions');
        setShowNewSessionModal(false);
        setNewSessionTitle('');
        setSelectedContentIds([]);
        navigate(`/chat/${newSession.data.id}`);
        toast.success('Chat session created successfully');
      },
      onError: (error) => {
        const errorMessage = extractErrorMessage(error, 'Error creating session');
        toast.error(errorMessage);
      }
    }
  );

  const deleteDatabaseChatMutation = useMutation(
    (chatId) => databaseAPI.deleteChat(chatId),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('sessions');
        toast.success('Database chat deleted successfully!');
      },
      onError: (error) => {
        const errorMessage = extractErrorMessage(error, 'Error deleting database chat');
        toast.error(errorMessage);
      }
    }
  );

  const deleteSessionMutation = useMutation(
    (id) => chatAPI.deleteSession(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('sessions');
        toast.success('Chat session deleted');
      },
      onError: (error) => {
        const errorMessage = extractErrorMessage(error, 'Error deleting session');
        toast.error(errorMessage);
      }
    }
  );

  const handleCreateSession = (e) => {
    e.preventDefault();
    if (selectedContentIds.length === 0) {
      toast.error('Please select at least one content item');
      return;
    }

    createSessionMutation.mutate({
      title: newSessionTitle || undefined,
      content_ids: selectedContentIds
    });
  };

  const handleDeleteSession = (id) => {
    if (window.confirm('Are you sure you want to delete this chat session?')) {
      deleteSessionMutation.mutate(id);
    }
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

  const getContentTypeIcon = (type) => {
    switch (type) {
      case 'youtube':
        return '🎥';
      case 'audio':
        return '🎵';
      case 'website':
        return '🌐';
      default:
        return '📄';
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Chat Sessions</h1>
          <p className="mt-2 text-gray-600">
            Manage your conversations and create new chat sessions
          </p>
        </div>
        <button
          onClick={() => setShowNewSessionModal(true)}
          className="btn-primary flex items-center space-x-2"
        >
          <Plus className="h-4 w-4" />
          <span>New Chat</span>
        </button>
      </div>

      {/* All Chats (Content + Database) */}
      {sessionsLoading || databaseChatsLoading ? (
        <div className="flex items-center justify-center h-64">
          <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-primary-600"></div>
        </div>
      ) : ((sessions && sessions.length > 0) || (databaseChats && databaseChats.length > 0)) ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {/* Content Chat Sessions */}
          {sessions && sessions.map((session) => (
            <div key={session.id} className="card p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <MessageSquare className="h-5 w-5 text-primary-600" />
                  <h3 className="font-semibold text-gray-900">
                    {session.title || `Chat ${session.id}`}
                  </h3>
                </div>
                <button
                  onClick={() => handleDeleteSession(session.id)}
                  className="p-1 text-red-600 hover:bg-red-50 rounded transition-colors"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              
              <div className="space-y-2 mb-4">
                <div className="flex items-center space-x-2 text-sm text-gray-600">
                  <FileText className="h-4 w-4" />
                  <span>{session.content_ids?.length || 0} content items</span>
                </div>
                <div className="flex items-center space-x-2 text-sm text-gray-600">
                  <Clock className="h-4 w-4" />
                  <span>{formatDate(session.updated_at || session.created_at)}</span>
                </div>
              </div>

              {session.content_ids && session.content_ids.length > 0 && content && (
                <div className="mb-4">
                  <p className="text-xs text-gray-500 mb-2">Content:</p>
                  <div className="flex flex-wrap gap-1">
                    {session.content_ids.slice(0, 3).map((contentId) => {
                      const contentItem = content.find(c => c.id === contentId);
                      return contentItem ? (
                        <span
                          key={contentId}
                          className="inline-flex items-center space-x-1 px-2 py-1 bg-gray-100 rounded text-xs"
                        >
                          <span>{getContentTypeIcon(contentItem.content_type)}</span>
                          <span className="truncate max-w-20">
                            {contentItem.title || 'Untitled'}
                          </span>
                        </span>
                      ) : null;
                    })}
                    {session.content_ids.length > 3 && (
                      <span className="text-xs text-gray-500">
                        +{session.content_ids.length - 3} more
                      </span>
                    )}
                  </div>
                </div>
              )}

              <button
                onClick={() => navigate(`/chat/${session.id}`)}
                className="w-full btn-primary"
              >
                Open Chat
              </button>
            </div>
          ))}
          
          {/* Database Chat Sessions */}
          {databaseChats && databaseChats.map((chat) => (
            <div key={`db-${chat.id}`} className="card p-6 hover:shadow-lg transition-shadow">
              <div className="flex items-start justify-between mb-4">
                <div className="flex items-center space-x-2">
                  <Database className="h-5 w-5 text-blue-600" />
                  <h3 className="font-semibold text-gray-900">
                    {chat.title || `Database Chat ${chat.id}`}
                  </h3>
                </div>
                <button
                  onClick={() => {
                    if (window.confirm('Are you sure you want to delete this database chat?')) {
                      deleteDatabaseChatMutation.mutate(chat.id);
                    }
                  }}
                  className="p-1 text-red-600 hover:bg-red-50 rounded transition-colors"
                  disabled={deleteDatabaseChatMutation.isLoading}
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
              
              <div className="space-y-2 mb-4">
                <div className="flex items-center space-x-2 text-sm text-gray-600">
                  <Database className="h-4 w-4" />
                  <span>{chat.connection?.name || 'Database'}</span>
                </div>
                <div className="flex items-center space-x-2 text-sm text-gray-600">
                  <span className="text-xs bg-blue-100 text-blue-800 px-2 py-1 rounded">
                    {chat.connection?.database_type || 'Unknown'}
                  </span>
                </div>
                <div className="flex items-center space-x-2 text-sm text-gray-600">
                  <Clock className="h-4 w-4" />
                  <span>{formatDate(chat.updated_at || chat.created_at)}</span>
                </div>
              </div>

              <button
                onClick={() => navigate(`/database/${chat.connection.id}/chat/${chat.id}`)}
                className="w-full btn-secondary flex items-center justify-center space-x-2"
              >
                <Database className="h-4 w-4" />
                <span>Open Database Chat</span>
              </button>
            </div>
          ))}
        </div>
      ) : (
        <div className="card p-12">
          <div className="text-center">
            <MessageSquare className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              No chat sessions yet
            </h3>
            <p className="text-gray-500 mb-6">
              Create your first chat session to start conversations with your content
            </p>
            <button
              onClick={() => setShowNewSessionModal(true)}
              className="btn-primary"
            >
              Create New Chat
            </button>
          </div>
        </div>
      )}

      {/* New Session Modal */}
      {showNewSessionModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-md w-full p-6">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">
              Create New Chat Session
            </h2>
            
            <form onSubmit={handleCreateSession} className="space-y-4">
              <div>
                <label htmlFor="title" className="block text-sm font-medium text-gray-700 mb-2">
                  Session Title (Optional)
                </label>
                <input
                  type="text"
                  id="title"
                  value={newSessionTitle}
                  onChange={(e) => setNewSessionTitle(e.target.value)}
                  placeholder="Enter a title for this chat session"
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Select Content
                </label>
                {contentLoading ? (
                  <div className="text-center py-4">
                    <div className="animate-spin rounded-full h-6 w-6 border-b-2 border-primary-600 mx-auto"></div>
                  </div>
                ) : content && content.length > 0 ? (
                  <div className="max-h-48 overflow-y-auto space-y-2">
                    {content.map((item) => (
                      <label key={item.id} className="flex items-center space-x-3 p-2 hover:bg-gray-50 rounded">
                        <input
                          type="checkbox"
                          checked={selectedContentIds.includes(item.id)}
                          onChange={(e) => {
                            if (e.target.checked) {
                              setSelectedContentIds([...selectedContentIds, item.id]);
                            } else {
                              setSelectedContentIds(selectedContentIds.filter(id => id !== item.id));
                            }
                          }}
                          className="rounded border-gray-300 text-primary-600 focus:ring-primary-500"
                        />
                        <span className="text-sm">{getContentTypeIcon(item.content_type)}</span>
                        <span className="text-sm text-gray-900 truncate">
                          {item.title || 'Untitled'}
                        </span>
                      </label>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-gray-500 py-4">
                    No content available. Please process some URLs first.
                  </p>
                )}
              </div>

              <div className="flex space-x-3 pt-4">
                <button
                  type="button"
                  onClick={() => setShowNewSessionModal(false)}
                  className="btn-secondary flex-1"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={selectedContentIds.length === 0 || createSessionMutation.isLoading}
                  className="btn-primary flex-1 disabled:opacity-50"
                >
                  {createSessionMutation.isLoading ? 'Creating...' : 'Create Chat'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default ChatList;

