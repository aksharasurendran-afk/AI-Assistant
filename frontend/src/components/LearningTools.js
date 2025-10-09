import React, { useState } from 'react';
import { BookOpen, FileText, Network, BarChart3 } from 'lucide-react';
import { chatAPI } from '../services/api';
import toast from 'react-hot-toast';
import FlashcardViewer from './FlashcardViewer';
import RevisionInterface from './RevisionInterface';
import MindMapViewer from './MindMapViewer';
import ComparisonReport from './ComparisonReport';

const LearningTools = ({ sessionId, contentCount = 0 }) => {
  const [activeMode, setActiveMode] = useState(null);
  const [loading, setLoading] = useState(false);
  const [data, setData] = useState(null);

  const handleFlashcards = async () => {
    if (contentCount === 0) {
      toast.error('Please add content to this chat session first');
      return;
    }

    try {
      setLoading(true);
      setActiveMode('flashcards');
      
      const response = await chatAPI.generateFlashcards(sessionId, 10);
      setData(response.data);
      
      if (!response.data.flashcards || response.data.flashcards.length === 0) {
        toast.error('No flashcards could be generated from this content');
        setActiveMode(null);
        return;
      }
      
      toast.success(`Generated ${response.data.flashcards.length} flashcards!`);
    } catch (error) {
      console.error('Error generating flashcards:', error);
      const errorMessage = error.response?.data?.detail || 'Failed to generate flashcards';
      toast.error(errorMessage);
      setActiveMode(null);
    } finally {
      setLoading(false);
    }
  };

  const handleRevision = async () => {
    if (contentCount === 0) {
      toast.error('Please add content to this chat session first');
      return;
    }

    try {
      setLoading(true);
      setActiveMode('revision');
      
      const response = await chatAPI.generateQuiz(sessionId, 5);
      setData(response.data);
      
      if (!response.data.questions || response.data.questions.length === 0) {
        toast.error('No revision questions could be generated from this content');
        setActiveMode(null);
        return;
      }
      
      toast.success(`Generated ${response.data.questions.length} revision questions!`);
    } catch (error) {
      console.error('Error generating quiz:', error);
      const errorMessage = error.response?.data?.detail || 'Failed to generate revision';
      toast.error(errorMessage);
      setActiveMode(null);
    } finally {
      setLoading(false);
    }
  };

  const handleMindMap = async () => {
    if (contentCount === 0) {
      toast.error('Please add content to this chat session first');
      return;
    }

    try {
      setLoading(true);
      setActiveMode('mindmap');
      
      const response = await chatAPI.generateMindMap(sessionId);
      setData(response.data);
      
      if (!response.data.nodes || response.data.nodes.length === 0) {
        toast.error('No mind map could be generated from this content');
        setActiveMode(null);
        return;
      }
      
      toast.success('Mind map generated successfully!');
    } catch (error) {
      console.error('Error generating mind map:', error);
      const errorMessage = error.response?.data?.detail || 'Failed to generate mind map';
      toast.error(errorMessage);
      setActiveMode(null);
    } finally {
      setLoading(false);
    }
  };

  const handleComparison = async () => {
    if (contentCount < 2) {
      toast.error('Need at least 2 content items for comparison');
      return;
    }

    try {
      setLoading(true);
      setActiveMode('comparison');
      
      const response = await chatAPI.generateComparison(sessionId);
      setData(response.data);
      
      if (!response.data.similarities && !response.data.differences) {
        toast.error('No comparison could be generated from this content');
        setActiveMode(null);
        return;
      }
      
      toast.success('Comparison report generated successfully!');
    } catch (error) {
      console.error('Error generating comparison:', error);
      toast.error('Failed to generate comparison');
      setActiveMode(null);
    } finally {
      setLoading(false);
    }
  };

  const closeModal = () => {
    setActiveMode(null);
    setData(null);
  };

  const isDisabled = contentCount === 0 || loading;

  return (
    <>
      {/* Learning Tools Buttons */}
      <div className="learning-tools bg-gradient-to-r from-blue-50 to-purple-50 border border-blue-200 rounded-lg p-4 mb-4">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-gray-700">Learning Tools</h3>
          <span className="text-xs text-gray-500">
            {contentCount} content{contentCount !== 1 ? 's' : ''}
          </span>
        </div>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2">
          <button
            onClick={handleFlashcards}
            disabled={isDisabled}
            className="learning-tool-btn flex flex-col items-center p-3 bg-white hover:bg-blue-50 border border-gray-200 hover:border-blue-300 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            title="Generate flashcards for studying key concepts"
          >
            <BookOpen className="h-5 w-5 text-blue-600 mb-1" />
            <span className="text-xs font-medium text-gray-700">Flashcards</span>
          </button>

          <button
            onClick={handleRevision}
            disabled={isDisabled}
            className="learning-tool-btn flex flex-col items-center p-3 bg-white hover:bg-green-50 border border-gray-200 hover:border-green-300 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            title="Review key concepts with revision questions"
          >
            <FileText className="h-5 w-5 text-green-600 mb-1" />
            <span className="text-xs font-medium text-gray-700">Revision</span>
          </button>

          <button
            onClick={handleMindMap}
            disabled={isDisabled}
            className="learning-tool-btn flex flex-col items-center p-3 bg-white hover:bg-purple-50 border border-gray-200 hover:border-purple-300 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            title="Visualize concepts and their relationships"
          >
            <Network className="h-5 w-5 text-purple-600 mb-1" />
            <span className="text-xs font-medium text-gray-700">Mind Map</span>
          </button>

          <button
            onClick={handleComparison}
            disabled={contentCount < 2 || loading}
            className="learning-tool-btn flex flex-col items-center p-3 bg-white hover:bg-orange-50 border border-gray-200 hover:border-orange-300 rounded-lg transition-all disabled:opacity-50 disabled:cursor-not-allowed"
            title="Compare and contrast different content pieces"
          >
            <BarChart3 className="h-5 w-5 text-orange-600 mb-1" />
            <span className="text-xs font-medium text-gray-700">Compare</span>
          </button>
        </div>

        {loading && (
          <div className="flex items-center justify-center mt-3 p-2">
            <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
            <span className="ml-2 text-sm text-gray-600">Generating...</span>
          </div>
        )}

        {contentCount === 0 && (
          <p className="text-xs text-gray-500 text-center mt-2">
            Add content to this chat session to use learning tools
          </p>
        )}
      </div>

      {/* Modal Overlays */}
      {activeMode === 'flashcards' && data && (
        <FlashcardViewer 
          flashcards={data.flashcards} 
          onClose={closeModal}
        />
      )}

      {activeMode === 'revision' && data && (
        <RevisionInterface 
          quiz={data} 
          onClose={closeModal}
        />
      )}

      {activeMode === 'mindmap' && data && (
        <MindMapViewer 
          mindmapData={data} 
          onClose={closeModal}
        />
      )}

      {activeMode === 'comparison' && data && (
        <ComparisonReport 
          comparisonData={data} 
          onClose={closeModal}
        />
      )}
    </>
  );
};

export default LearningTools;