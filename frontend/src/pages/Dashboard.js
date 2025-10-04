import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from 'react-query';
import { contentAPI, chatAPI } from '../services/api';
import { Plus, MessageSquare, FileText, ExternalLink, Clock } from 'lucide-react';
import toast from 'react-hot-toast';
import YouTubeFallbackModal from '../components/YouTubeFallbackModal';

const Dashboard = () => {
  const [url, setUrl] = useState('');
  const [processing, setProcessing] = useState(false);
  const [showFallbackModal, setShowFallbackModal] = useState(false);
  const [fallbackData, setFallbackData] = useState({ url: '', errorMessage: '' });

  const { data: content, refetch: refetchContent } = useQuery(
    'content',
    () => contentAPI.getContent().then(res => res.data),
    { refetchOnWindowFocus: false }
  );

  const { data: sessions, refetch: refetchSessions } = useQuery(
    'sessions',
    () => chatAPI.getSessions().then(res => res.data),
    { refetchOnWindowFocus: false }
  );

  const isYouTubeUrl = (url) => {
    return url.includes('youtube.com') || url.includes('youtu.be');
  };

  const isYouTubeFailure = (errorMessage) => {
    const youtubeErrorIndicators = [
      'bot detection',
      'Sign in to confirm',
      'protected by YouTube',
      'no speech detected',
      'transcription failed'
    ];
    return youtubeErrorIndicators.some(indicator => 
      errorMessage.toLowerCase().includes(indicator.toLowerCase())
    );
  };

  const handleProcessUrl = async (e) => {
    e.preventDefault();
    if (!url.trim()) {
      toast.error('Please enter a URL');
      return;
    }

    setProcessing(true);
    try {
      const response = await contentAPI.processUrl({ url: url.trim() });
      toast.success(`${response.data.content_type} content processed successfully!`);
      setUrl('');
      // Force refresh of both content and sessions
      await Promise.all([refetchContent(), refetchSessions()]);
    } catch (error) {
      console.error('Processing error:', error);
      const errorMessage = error.response?.data?.detail || 'Error processing URL';
      
      // Check if this is a YouTube URL with a specific YouTube-related error
      if (isYouTubeUrl(url) && isYouTubeFailure(errorMessage)) {
        // Show fallback modal instead of generic error
        setFallbackData({
          url: url.trim(),
          errorMessage: errorMessage
        });
        setShowFallbackModal(true);
      } else {
        // Show generic error for non-YouTube failures
        toast.error(errorMessage);
      }
    } finally {
      setProcessing(false);
    }
  };

  const handleFallbackSuccess = (processedContent) => {
    // Refresh content list and show success message
    refetchContent();
    refetchSessions();
    setShowFallbackModal(false);
    setUrl('');
  };

  const getContentTypeIcon = (type) => {
    switch (type) {
      case 'youtube':
        return '🎥';
      case 'audio':
      case 'uploaded_audio':
        return '🎵';
      case 'website':
        return '🌐';
      case 'manual_transcript':
        return '📝';
      default:
        return '📄';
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

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
          <p className="mt-2 text-gray-600">
            Process URLs and start conversations with your content
          </p>
        </div>
      </div>

      {/* URL Processing */}
      <div className="card p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">
          Process New Content
        </h2>
        <form onSubmit={handleProcessUrl} className="space-y-4">
          <div>
            <label htmlFor="url" className="block text-sm font-medium text-gray-700 mb-2">
              Enter URL (YouTube, Audio, or Website)
            </label>
            <div className="flex space-x-4">
              <input
                type="url"
                id="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://www.youtube.com/watch?v=..."
                className="input-field flex-1"
                disabled={processing}
              />
              <button
                type="submit"
                disabled={processing}
                className="btn-primary flex items-center space-x-2 disabled:opacity-50"
              >
                <Plus className="h-4 w-4" />
                <span>{processing ? 'Processing...' : 'Process'}</span>
              </button>
            </div>
          </div>
        </form>
      </div>

      {/* Recent Content */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Recent Content</h2>
            <Link
              to="/content"
              className="text-primary-600 hover:text-primary-700 text-sm font-medium"
            >
              View all
            </Link>
          </div>
          
          {content && content.length > 0 ? (
            <div className="space-y-3">
              {content.slice(0, 5).map((item) => (
                <div key={item.id} className="flex items-start space-x-3 p-3 bg-gray-50 rounded-lg">
                  <span className="text-2xl">{getContentTypeIcon(item.content_type)}</span>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-gray-900 truncate">
                      {item.title || 'Untitled'}
                    </h3>
                    <p className="text-xs text-gray-500 mt-1">
                      {item.content_type} • {formatDate(item.created_at)}
                    </p>
                  </div>
                  <Link
                    to={`/content/${item.id}`}
                    className="text-primary-600 hover:text-primary-700"
                  >
                    <ExternalLink className="h-4 w-4" />
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-500">No content processed yet</p>
              <p className="text-sm text-gray-400 mt-1">
                Process your first URL above to get started
              </p>
            </div>
          )}
        </div>

        {/* Recent Chat Sessions */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Recent Chats</h2>
            <Link
              to="/chat"
              className="text-primary-600 hover:text-primary-700 text-sm font-medium"
            >
              View all
            </Link>
          </div>
          
          {sessions && sessions.length > 0 ? (
            <div className="space-y-3">
              {sessions.slice(0, 5).map((session) => (
                <div key={session.id} className="flex items-start space-x-3 p-3 bg-gray-50 rounded-lg">
                  <MessageSquare className="h-5 w-5 text-primary-600 mt-0.5" />
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-gray-900 truncate">
                      {session.title || `Chat ${session.id}`}
                    </h3>
                    <p className="text-xs text-gray-500 mt-1">
                      {session.content_ids?.length || 0} content items • {formatDate(session.updated_at || session.created_at)}
                    </p>
                  </div>
                  <Link
                    to={`/chat/${session.id}`}
                    className="text-primary-600 hover:text-primary-700"
                  >
                    <ExternalLink className="h-4 w-4" />
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <MessageSquare className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-500">No chat sessions yet</p>
              <p className="text-sm text-gray-400 mt-1">
                Create a new chat session to start conversations
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="card p-6">
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Quick Actions</h2>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Link
            to="/content"
            className="flex items-center space-x-3 p-4 bg-primary-50 rounded-lg hover:bg-primary-100 transition-colors"
          >
            <FileText className="h-6 w-6 text-primary-600" />
            <div>
              <h3 className="font-medium text-gray-900">Manage Content</h3>
              <p className="text-sm text-gray-600">View and organize your processed content</p>
            </div>
          </Link>
          
          <Link
            to="/chat"
            className="flex items-center space-x-3 p-4 bg-green-50 rounded-lg hover:bg-green-100 transition-colors"
          >
            <MessageSquare className="h-6 w-6 text-green-600" />
            <div>
              <h3 className="font-medium text-gray-900">New Chat</h3>
              <p className="text-sm text-gray-600">Start a new conversation</p>
            </div>
          </Link>
          
          <Link
            to="/chat"
            className="flex items-center space-x-3 p-4 bg-blue-50 rounded-lg hover:bg-blue-100 transition-colors"
          >
            <Clock className="h-6 w-6 text-blue-600" />
            <div>
              <h3 className="font-medium text-gray-900">Chat History</h3>
              <p className="text-sm text-gray-600">View all your conversations</p>
            </div>
          </Link>
        </div>
      </div>

      {/* YouTube Fallback Modal */}
      <YouTubeFallbackModal
        isOpen={showFallbackModal}
        onClose={() => setShowFallbackModal(false)}
        url={fallbackData.url}
        errorMessage={fallbackData.errorMessage}
        onSuccess={handleFallbackSuccess}
      />
    </div>
  );
};

export default Dashboard;

