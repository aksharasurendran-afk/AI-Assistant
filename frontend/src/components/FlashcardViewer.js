import React, { useState } from 'react';
import { X, ChevronLeft, ChevronRight, RotateCcw, Download } from 'lucide-react';
import { downloadFlashcards } from '../utils/downloadUtils';
import toast from 'react-hot-toast';

const FlashcardViewer = ({ flashcards, onClose }) => {
  const [currentIndex, setCurrentIndex] = useState(0);
  const [showAnswer, setShowAnswer] = useState(false);
  const [completedCards, setCompletedCards] = useState(new Set());
  
  const currentCard = flashcards[currentIndex];
  const progress = ((currentIndex + 1) / flashcards.length) * 100;

  const nextCard = () => {
    if (currentIndex < flashcards.length - 1) {
      setCurrentIndex(currentIndex + 1);
      setShowAnswer(false);
    }
  };

  const prevCard = () => {
    if (currentIndex > 0) {
      setCurrentIndex(currentIndex - 1);
      setShowAnswer(false);
    }
  };

  const flipCard = () => {
    setShowAnswer(!showAnswer);
    if (!showAnswer) {
      setCompletedCards(prev => new Set(prev).add(currentIndex));
    }
  };

  const resetProgress = () => {
    setCurrentIndex(0);
    setShowAnswer(false);
    setCompletedCards(new Set());
  };

  const handleDownload = () => {
    try {
      downloadFlashcards(flashcards);
      toast.success('Flashcards downloaded successfully!');
    } catch (error) {
      toast.error('Failed to download flashcards');
    }
  };

  const getDifficultyColor = (difficulty) => {
    switch (difficulty?.toLowerCase()) {
      case 'easy': return 'text-green-600 bg-green-100';
      case 'medium': return 'text-yellow-600 bg-yellow-100';
      case 'hard': return 'text-red-600 bg-red-100';
      default: return 'text-gray-600 bg-gray-100';
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-500 to-purple-600 text-white p-4">
          <div className="flex items-center justify-between mb-2">
            <h2 className="text-xl font-bold">Flashcards Study Session</h2>
            <div className="flex items-center space-x-2">
              <button
                onClick={handleDownload}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
                title="Download flashcards"
              >
                <Download className="h-4 w-4" />
              </button>
              <button
                onClick={resetProgress}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
                title="Reset progress"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
              <button
                onClick={onClose}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
          
          {/* Progress bar */}
          <div className="w-full bg-white bg-opacity-20 rounded-full h-2">
            <div 
              className="bg-white h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          
          <div className="flex justify-between items-center mt-2 text-sm">
            <span>{currentIndex + 1} / {flashcards.length}</span>
            <span>{completedCards.size} reviewed</span>
          </div>
        </div>

        {/* Flashcard */}
        <div className="p-6">
          <div className="relative">
            {/* Difficulty badge */}
            {currentCard.difficulty && (
              <div className="absolute top-0 right-0 -mt-2 -mr-2">
                <span className={`inline-block px-2 py-1 rounded-full text-xs font-medium ${getDifficultyColor(currentCard.difficulty)}`}>
                  {currentCard.difficulty}
                </span>
              </div>
            )}

            {/* Card content */}
            <div 
              className="bg-gray-50 rounded-lg p-8 min-h-[300px] flex items-center justify-center cursor-pointer hover:bg-gray-100 transition-colors"
              onClick={flipCard}
            >
              <div className="text-center">
                {!showAnswer ? (
                  <>
                    <div className="text-sm text-gray-500 mb-4">QUESTION</div>
                    <h3 className="text-xl font-semibold text-gray-800 leading-relaxed">
                      {currentCard.question}
                    </h3>
                    <div className="mt-6 text-sm text-gray-500">
                      Click to reveal answer
                    </div>
                  </>
                ) : (
                  <>
                    <div className="text-sm text-blue-500 mb-4">ANSWER</div>
                    <div className="text-lg text-gray-800 leading-relaxed whitespace-pre-wrap">
                      {currentCard.answer}
                    </div>
                    <div className="mt-6 text-sm text-gray-500">
                      Click to flip back
                    </div>
                  </>
                )}
              </div>
            </div>

            {/* Completion indicator */}
            {completedCards.has(currentIndex) && (
              <div className="absolute top-4 left-4">
                <div className="w-3 h-3 bg-green-500 rounded-full"></div>
              </div>
            )}
          </div>

          {/* Navigation */}
          <div className="flex justify-between items-center mt-6">
            <button
              onClick={prevCard}
              disabled={currentIndex === 0}
              className="flex items-center space-x-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <ChevronLeft className="h-4 w-4" />
              <span>Previous</span>
            </button>

            <button
              onClick={flipCard}
              className="px-6 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg transition-colors"
            >
              {showAnswer ? 'Show Question' : 'Show Answer'}
            </button>

            <button
              onClick={nextCard}
              disabled={currentIndex === flashcards.length - 1}
              className="flex items-center space-x-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              <span>Next</span>
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>

          {/* Study stats */}
          {currentIndex === flashcards.length - 1 && completedCards.size === flashcards.length && (
            <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg text-center">
              <div className="text-green-700 font-medium mb-2">🎉 Study Session Complete!</div>
              <div className="text-sm text-green-600">
                You've reviewed all {flashcards.length} flashcards. Great work!
              </div>
              <button
                onClick={resetProgress}
                className="mt-3 px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg text-sm transition-colors"
              >
                Study Again
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default FlashcardViewer;