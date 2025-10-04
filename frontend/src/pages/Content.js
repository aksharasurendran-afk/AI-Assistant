import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { useParams, useNavigate } from 'react-router-dom';
import { contentAPI } from '../services/api';
import { Trash2, ExternalLink, FileText, Play, Globe, Download } from 'lucide-react';
import toast from 'react-hot-toast';
import { downloadTranscript, downloadSummary, downloadComplete } from '../utils/downloadUtils';

const Content = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [selectedContent, setSelectedContent] = useState(null);
  const [isFetchingTranscript, setIsFetchingTranscript] = useState(false);
  const [isFetchingSummary, setIsFetchingSummary] = useState(false);
  const [transcriptText, setTranscriptText] = useState('');
  const [summaryText, setSummaryText] = useState('');
  const [showTranscript, setShowTranscript] = useState(false);
  const queryClient = useQueryClient();

  const { data: content, isLoading } = useQuery(
    'content',
    () => contentAPI.getContent().then(res => res.data)
  );

  // Auto-select content based on URL parameter
  useEffect(() => {
    if (content && id) {
      const contentItem = content.find(item => item.id === parseInt(id));
      if (contentItem) {
        setSelectedContent(contentItem);
      } else {
        // If content ID not found, redirect to content list
        navigate('/content', { replace: true });
        toast.error('Content not found');
      }
    }
  }, [content, id, navigate]);

  const deleteContentMutation = useMutation(
    (id) => contentAPI.deleteContent(id),
    {
      onSuccess: () => {
        queryClient.invalidateQueries('content');
        toast.success('Content deleted successfully');
        setSelectedContent(null);
      },
      onError: (error) => {
        toast.error(error.response?.data?.detail || 'Error deleting content');
      }
    }
  );

  const getContentTypeIcon = (type) => {
    switch (type) {
      case 'youtube':
        return <Play className="h-5 w-5 text-red-600" />;
      case 'audio':
      case 'uploaded_audio':
        return <FileText className="h-5 w-5 text-blue-600" />;
      case 'website':
        return <Globe className="h-5 w-5 text-green-600" />;
      case 'manual_transcript':
        return <FileText className="h-5 w-5 text-purple-600" />;
      default:
        return <FileText className="h-5 w-5 text-gray-600" />;
    }
  };

  const handleShowTranscript = async () => {
    if (!selectedContent) return;
    
    // If transcript is already available in selectedContent, just show it
    if (selectedContent.transcript) {
      setTranscriptText(selectedContent.transcript);
      setShowTranscript(true);
      return;
    }
    
    // Otherwise fetch it from API
    try {
      setIsFetchingTranscript(true);
      const res = await contentAPI.getTranscript(selectedContent.id);
      setTranscriptText(res.data?.transcript || 'No transcript available');
      setShowTranscript(true);
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to fetch transcript');
    } finally {
      setIsFetchingTranscript(false);
    }
  };

  const handleShowSummary = async () => {
    if (!selectedContent) return;
    try {
      setIsFetchingSummary(true);
      setSummaryText('');
      const res = await contentAPI.getSummary(selectedContent.id);
      setSummaryText(res.data?.summary || '');
      if (!res.data?.summary) {
        toast('No summary available for this item yet.', { icon: 'ℹ️' });
      }
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to generate summary');
    } finally {
      setIsFetchingSummary(false);
    }
  };

  const handleContentSelect = (contentItem) => {
    setSelectedContent(contentItem);
    // Update URL to reflect selected content
    navigate(`/content/${contentItem.id}`, { replace: true });
    // Reset states when selecting new content
    setTranscriptText('');
    setSummaryText('');
    setShowTranscript(false);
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

  const handleDelete = (id) => {
    if (window.confirm('Are you sure you want to delete this content?')) {
      deleteContentMutation.mutate(id);
    }
  };

  const handleDownloadTranscript = async () => {
    if (!selectedContent) return;
    
    try {
      let transcript = transcriptText;
      
      // If transcript isn't loaded, fetch it first
      if (!transcript) {
        if (selectedContent.transcript) {
          transcript = selectedContent.transcript;
        } else {
          setIsFetchingTranscript(true);
          const res = await contentAPI.getTranscript(selectedContent.id);
          transcript = res.data?.transcript;
        }
      }
      
      if (!transcript) {
        toast.error('No transcript available for download');
        return;
      }
      
      downloadTranscript(selectedContent, transcript);
      toast.success('Transcript downloaded successfully!');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Failed to download transcript');
    } finally {
      setIsFetchingTranscript(false);
    }
  };

  const handleDownloadSummary = async () => {
    if (!selectedContent) return;
    
    try {
      let summary = summaryText;
      
      // If summary isn't loaded, fetch it first
      if (!summary) {
        setIsFetchingSummary(true);
        const res = await contentAPI.getSummary(selectedContent.id);
        summary = res.data?.summary;
      }
      
      if (!summary) {
        toast.error('No summary available for download');
        return;
      }
      
      downloadSummary(selectedContent, summary);
      toast.success('Summary downloaded successfully!');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Failed to download summary');
    } finally {
      setIsFetchingSummary(false);
    }
  };

  const handleDownloadComplete = async () => {
    if (!selectedContent) return;
    
    try {
      let transcript = transcriptText;
      let summary = summaryText;
      
      // Fetch transcript if not available
      if (!transcript) {
        if (selectedContent.transcript) {
          transcript = selectedContent.transcript;
        } else {
          try {
            const res = await contentAPI.getTranscript(selectedContent.id);
            transcript = res.data?.transcript;
          } catch (error) {
            console.warn('Could not fetch transcript for complete download');
          }
        }
      }
      
      // Fetch summary if not available
      if (!summary) {
        try {
          const res = await contentAPI.getSummary(selectedContent.id);
          summary = res.data?.summary;
        } catch (error) {
          console.warn('Could not fetch summary for complete download');
        }
      }
      
      if (!transcript && !summary) {
        toast.error('No content available for download');
        return;
      }
      
      downloadComplete(selectedContent, transcript, summary);
      toast.success('Complete content package downloaded successfully!');
    } catch (error) {
      console.error('Download error:', error);
      toast.error('Failed to download complete content');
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
          <h1 className="text-3xl font-bold text-gray-900">Content Library</h1>
          <p className="mt-2 text-gray-600">
            Manage your processed URLs and content
          </p>
        </div>
      </div>

      {content && content.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Content List */}
          <div className="lg:col-span-1">
            <div className="card p-4">
              <h2 className="text-lg font-semibold text-gray-900 mb-4">
                All Content ({content.length})
              </h2>
              <div className="space-y-2">
                {content.map((item) => (
                  <div
                    key={item.id}
                    className={`p-3 rounded-lg cursor-pointer transition-colors ${
                      selectedContent?.id === item.id
                        ? 'bg-primary-100 border border-primary-300'
                        : 'bg-gray-50 hover:bg-gray-100'
                    }`}
                    onClick={() => handleContentSelect(item)}
                  >
                    <div className="flex items-start space-x-3">
                      {getContentTypeIcon(item.content_type)}
                      <div className="flex-1 min-w-0">
                        <h3 className="text-sm font-medium text-gray-900 truncate">
                          {item.title || 'Untitled'}
                        </h3>
                        <p className="text-xs text-gray-500 mt-1">
                          {item.content_type} • {formatDate(item.created_at)}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Content Details */}
          <div className="lg:col-span-2">
            {selectedContent ? (
              <div className="card p-6">
                <div className="flex justify-between items-start mb-4">
                  <div className="flex items-start space-x-3">
                    {getContentTypeIcon(selectedContent.content_type)}
                    <div>
                      <h2 className="text-xl font-semibold text-gray-900">
                        {selectedContent.title || 'Untitled'}
                      </h2>
                      <p className="text-sm text-gray-500 mt-1">
                        {selectedContent.content_type} • {formatDate(selectedContent.created_at)}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-col space-y-3">
                    {/* Primary Actions */}
                    <div className="flex flex-wrap gap-2">
                      <a
                        href={selectedContent.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn-secondary flex items-center space-x-1"
                      >
                        <ExternalLink className="h-4 w-4" />
                        <span>Open</span>
                      </a>
                      <button
                        onClick={handleShowTranscript}
                        className="btn-secondary flex items-center space-x-1"
                        disabled={isFetchingTranscript}
                      >
                        <FileText className="h-4 w-4" />
                        <span>{isFetchingTranscript ? 'Loading…' : 'Transcript'}</span>
                      </button>
                      <button
                        onClick={handleShowSummary}
                        className="btn-secondary flex items-center space-x-1"
                        disabled={isFetchingSummary}
                      >
                        <FileText className="h-4 w-4" />
                        <span>{isFetchingSummary ? 'Summarizing…' : 'Summary'}</span>
                      </button>
                      <button
                        onClick={() => handleDelete(selectedContent.id)}
                        className="btn-secondary flex items-center space-x-1 text-red-600 hover:text-red-700 hover:bg-red-50"
                      >
                        <Trash2 className="h-4 w-4" />
                        <span>Delete</span>
                      </button>
                    </div>
                    
                    {/* Download Complete Action */}
                    <div className="flex flex-wrap gap-2">
                      <button
                        onClick={handleDownloadComplete}
                        className="btn-primary flex items-center space-x-1 text-sm bg-green-600 hover:bg-green-700"
                        title="Download both transcript and summary in one file"
                      >
                        <Download className="h-3 w-3" />
                        <span>Download Complete</span>
                      </button>
                    </div>
                  </div>
                </div>

                {selectedContent.description && (
                  <div className="mb-4">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Description</h3>
                    <p className="text-sm text-gray-600">{selectedContent.description}</p>
                  </div>
                )}

                {selectedContent.metadata && (
                  <div className="mb-4">
                    <h3 className="text-sm font-medium text-gray-700 mb-2">Metadata</h3>
                    <div className="bg-gray-50 p-3 rounded-lg">
                      <pre className="text-xs text-gray-600 whitespace-pre-wrap">
                        {JSON.stringify(selectedContent.metadata, null, 2)}
                      </pre>
                    </div>
                  </div>
                )}

                {summaryText && (
                  <div className="mb-4">
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="text-sm font-medium text-gray-700">Summary</h3>
                      <button
                        onClick={handleDownloadSummary}
                        className="btn-secondary flex items-center space-x-1 text-xs py-1 px-2"
                        title="Download this summary"
                      >
                        <Download className="h-3 w-3" />
                        <span>Download</span>
                      </button>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg max-h-96 overflow-y-auto">
                      <pre className="text-sm text-gray-600 whitespace-pre-wrap">
                        {summaryText}
                      </pre>
                    </div>
                  </div>
                )}

                {(showTranscript && transcriptText) && (
                  <div>
                    <div className="flex items-center justify-between mb-2">
                      <h3 className="text-sm font-medium text-gray-700">Transcript</h3>
                      <button
                        onClick={handleDownloadTranscript}
                        className="btn-secondary flex items-center space-x-1 text-xs py-1 px-2"
                        title="Download this transcript"
                      >
                        <Download className="h-3 w-3" />
                        <span>Download</span>
                      </button>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg max-h-96 overflow-y-auto">
                      <pre className="text-sm text-gray-600 whitespace-pre-wrap">
                        {transcriptText}
                      </pre>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="card p-6">
                <div className="text-center py-12">
                  <FileText className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <h3 className="text-lg font-medium text-gray-900 mb-2">
                    Select content to view details
                  </h3>
                  <p className="text-gray-500">
                    Choose an item from the list to see its details and transcript
                  </p>
                </div>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="card p-12">
          <div className="text-center">
            <FileText className="h-16 w-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">
              No content yet
            </h3>
            <p className="text-gray-500 mb-6">
              Process your first URL to get started with the AI Assistant
            </p>
            <a
              href="/"
              className="btn-primary"
            >
              Go to Dashboard
            </a>
          </div>
        </div>
      )}
    </div>
  );
};

export default Content;

