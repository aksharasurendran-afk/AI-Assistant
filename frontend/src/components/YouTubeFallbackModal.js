import React, { useState } from 'react';
import { X, Upload, FileText, Copy, AlertCircle } from 'lucide-react';
import { contentAPI } from '../services/api';
import toast from 'react-hot-toast';

const YouTubeFallbackModal = ({ isOpen, onClose, url, onSuccess, errorMessage }) => {
  const [activeTab, setActiveTab] = useState('manual');
  const [transcript, setTranscript] = useState('');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [uploadFile, setUploadFile] = useState(null);
  const [processing, setProcessing] = useState(false);

  if (!isOpen) return null;

  const handleManualSubmit = async (e) => {
    e.preventDefault();
    if (!transcript.trim()) {
      toast.error('Please enter a transcript');
      return;
    }

    setProcessing(true);
    try {
      const response = await contentAPI.submitManualTranscript({
        url,
        transcript: transcript.trim(),
        title: title.trim() || undefined,
        description: description.trim() || undefined
      });
      
      toast.success('Manual transcript processed successfully!');
      onSuccess(response.data);
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error processing manual transcript');
    } finally {
      setProcessing(false);
    }
  };

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!uploadFile) {
      toast.error('Please select a file to upload');
      return;
    }

    setProcessing(true);
    try {
      const formData = new FormData();
      formData.append('audio_file', uploadFile);
      if (title.trim()) formData.append('title', title.trim());
      if (description.trim()) formData.append('description', description.trim());

      const response = await contentAPI.uploadAudio(formData);
      
      toast.success('Audio file processed successfully!');
      onSuccess(response.data);
      onClose();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Error processing audio file');
    } finally {
      setProcessing(false);
    }
  };

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      // Check file type
      if (file.type.startsWith('audio/') || file.type.startsWith('video/')) {
        setUploadFile(file);
      } else {
        toast.error('Please select an audio or video file');
        e.target.value = '';
      }
    }
  };

  const copyInstructions = () => {
    const instructions = `1. Go to the YouTube video: ${url}
2. Right-click on the video and select "Open transcript" or look for the three-dot menu and select "Show transcript"
3. Copy the entire transcript text
4. Paste it in the text area below`;
    
    navigator.clipboard.writeText(instructions);
    toast.success('Instructions copied to clipboard!');
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-lg max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="flex items-center justify-between p-6 border-b">
          <div>
            <h2 className="text-xl font-semibold text-gray-900">
              Alternative Processing Options
            </h2>
            <p className="text-sm text-gray-600 mt-1">
              YouTube processing blocked - choose an alternative method
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <X className="h-6 w-6" />
          </button>
        </div>

        {/* Error Message */}
        {errorMessage && (
          <div className="mx-6 mt-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-start space-x-2">
            <AlertCircle className="h-5 w-5 text-red-500 mt-0.5 flex-shrink-0" />
            <div>
              <p className="text-sm font-medium text-red-800">Processing Failed</p>
              <p className="text-sm text-red-700 mt-1">YouTube Bot Detection - YouTube has detected automated access and is blocking requests.</p>
            </div>
          </div>
        )}

        {/* URL Display */}
        <div className="px-6 pt-4">
          <div className="bg-gray-50 rounded-lg p-3">
            <p className="text-sm font-medium text-gray-700 mb-1">Video URL:</p>
            <p className="text-sm text-gray-600 break-all">{url}</p>
          </div>
        </div>

        {/* Tabs */}
        <div className="px-6 pt-4">
          <div className="border-b border-gray-200">
            <nav className="-mb-px flex space-x-8">
              <button
                onClick={() => setActiveTab('manual')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === 'manual'
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <FileText className="h-4 w-4 inline mr-2" />
                Manual Transcript
              </button>
              <button
                onClick={() => setActiveTab('upload')}
                className={`pb-2 px-1 border-b-2 font-medium text-sm ${
                  activeTab === 'upload'
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <Upload className="h-4 w-4 inline mr-2" />
                Upload Audio
              </button>
            </nav>
          </div>
        </div>

        {/* Tab Content */}
        <div className="p-6">
          {activeTab === 'manual' && (
            <div className="space-y-4">
              <div>
                <div className="flex items-center justify-between mb-2">
                  <p className="text-sm font-medium text-gray-700">
                    How to get the transcript:
                  </p>
                  <button
                    onClick={copyInstructions}
                    className="text-xs text-primary-600 hover:text-primary-700 flex items-center space-x-1"
                  >
                    <Copy className="h-3 w-3" />
                    <span>Copy instructions</span>
                  </button>
                </div>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <ol className="text-sm text-blue-800 space-y-1">
                    <li>1. Go to the YouTube video</li>
                    <li>2. Right-click and select "Open transcript" or use the three-dot menu</li>
                    <li>3. Copy the transcript text</li>
                    <li>4. Paste it below</li>
                  </ol>
                </div>
              </div>

              <form onSubmit={handleManualSubmit} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Title (optional)
                    </label>
                    <input
                      type="text"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="Video title"
                      className="input-field"
                      disabled={processing}
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Description (optional)
                    </label>
                    <input
                      type="text"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="Brief description"
                      className="input-field"
                      disabled={processing}
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Transcript *
                  </label>
                  <textarea
                    value={transcript}
                    onChange={(e) => setTranscript(e.target.value)}
                    placeholder="Paste the YouTube transcript here..."
                    rows={8}
                    className="input-field"
                    disabled={processing}
                    required
                  />
                  <p className="text-xs text-gray-500 mt-1">
                    Paste the complete transcript from YouTube
                  </p>
                </div>

                <div className="flex justify-end space-x-3">
                  <button
                    type="button"
                    onClick={onClose}
                    className="btn-secondary"
                    disabled={processing}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn-primary disabled:opacity-50"
                    disabled={processing || !transcript.trim()}
                  >
                    {processing ? 'Processing...' : 'Submit Transcript'}
                  </button>
                </div>
              </form>
            </div>
          )}

          {activeTab === 'upload' && (
            <div className="space-y-4">
              <div>
                <p className="text-sm font-medium text-gray-700 mb-2">
                  Upload audio or video file:
                </p>
                <div className="bg-blue-50 border border-blue-200 rounded-lg p-3">
                  <p className="text-sm text-blue-800">
                    Download the audio/video from YouTube using a tool like yt-dlp, 
                    then upload it here for transcription using our local AI model.
                  </p>
                </div>
              </div>

              <form onSubmit={handleFileUpload} className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Title (optional)
                    </label>
                    <input
                      type="text"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      placeholder="File title"
                      className="input-field"
                      disabled={processing}
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Description (optional)
                    </label>
                    <input
                      type="text"
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      placeholder="Brief description"
                      className="input-field"
                      disabled={processing}
                    />
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Audio/Video File *
                  </label>
                  <div className="mt-1 flex justify-center px-6 pt-5 pb-6 border-2 border-gray-300 border-dashed rounded-md">
                    <div className="space-y-1 text-center">
                      <Upload className="mx-auto h-12 w-12 text-gray-400" />
                      <div className="flex text-sm text-gray-600">
                        <label
                          htmlFor="file-upload"
                          className="relative cursor-pointer bg-white rounded-md font-medium text-primary-600 hover:text-primary-500 focus-within:outline-none focus-within:ring-2 focus-within:ring-offset-2 focus-within:ring-primary-500"
                        >
                          <span>Upload a file</span>
                          <input
                            id="file-upload"
                            name="file-upload"
                            type="file"
                            accept="audio/*,video/*"
                            className="sr-only"
                            onChange={handleFileChange}
                            disabled={processing}
                          />
                        </label>
                        <p className="pl-1">or drag and drop</p>
                      </div>
                      <p className="text-xs text-gray-500">
                        Audio or video files up to 100MB
                      </p>
                    </div>
                  </div>
                  {uploadFile && (
                    <div className="mt-2 p-2 bg-green-50 border border-green-200 rounded-lg">
                      <p className="text-sm text-green-800">
                        Selected: {uploadFile.name} ({Math.round(uploadFile.size / 1024 / 1024 * 100) / 100} MB)
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex justify-end space-x-3">
                  <button
                    type="button"
                    onClick={onClose}
                    className="btn-secondary"
                    disabled={processing}
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="btn-primary disabled:opacity-50"
                    disabled={processing || !uploadFile}
                  >
                    {processing ? 'Processing...' : 'Upload & Process'}
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default YouTubeFallbackModal;