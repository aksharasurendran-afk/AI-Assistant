import React from 'react';
import { X, Download, CheckCircle, HelpCircle } from 'lucide-react';
import { downloadQuiz } from '../utils/downloadUtils';
import toast from 'react-hot-toast';

const RevisionInterface = ({ quiz, onClose }) => {
  const handleDownload = () => {
    try {
      downloadQuiz(quiz);
      toast.success('Revision questions downloaded successfully!');
    } catch (error) {
      toast.error('Failed to download revision questions');
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-green-500 to-blue-600 text-white p-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold">{quiz.title || 'Revision Questions'}</h2>
              <p className="text-sm opacity-90">{quiz.questions?.length || 0} questions for review</p>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={handleDownload}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
                title="Download revision questions"
              >
                <Download className="h-4 w-4" />
              </button>
              <button
                onClick={onClose}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-6 overflow-auto max-h-[calc(90vh-120px)]">
          {quiz.questions && quiz.questions.length > 0 ? (
            <div className="space-y-6">
              {quiz.questions.map((question, index) => (
                <div key={index} className="bg-gray-50 rounded-lg p-6">
                  {/* Question Header */}
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex items-center space-x-2">
                      <span className="bg-green-500 text-white rounded-full w-8 h-8 flex items-center justify-center text-sm font-bold">
                        {index + 1}
                      </span>
                      <span className="text-xs font-medium px-2 py-1 bg-green-100 text-green-700 rounded">
                        {question.type === 'multiple_choice' ? 'Multiple Choice' : 'True/False'}
                      </span>
                    </div>
                  </div>

                  {/* Question */}
                  <div className="mb-4">
                    <h3 className="text-lg font-semibold text-gray-800 leading-relaxed">
                      {question.question}
                    </h3>
                  </div>

                  {/* Answer Options */}
                  <div className="mb-4">
                    {question.type === 'multiple_choice' && question.options ? (
                      <div className="space-y-2">
                        {question.options.map((option, optIndex) => {
                          const isCorrect = optIndex === question.correct;
                          return (
                            <div 
                              key={optIndex} 
                              className={`flex items-center p-3 rounded-lg border-2 ${
                                isCorrect 
                                  ? 'border-green-500 bg-green-50' 
                                  : 'border-gray-200 bg-white'
                              }`}
                            >
                              <span className="mr-3 font-medium text-gray-600">
                                {String.fromCharCode(65 + optIndex)}.
                              </span>
                              <span className="flex-1">{option}</span>
                              {isCorrect && (
                                <CheckCircle className="h-5 w-5 text-green-600 ml-2" />
                              )}
                            </div>
                          );
                        })}
                      </div>
                    ) : question.type === 'true_false' ? (
                      <div className="space-y-2">
                        <div className={`flex items-center p-3 rounded-lg border-2 ${
                          question.correct === true 
                            ? 'border-green-500 bg-green-50' 
                            : 'border-gray-200 bg-white'
                        }`}>
                          <span className="mr-3 font-medium text-gray-600">A.</span>
                          <span className="flex-1">True</span>
                          {question.correct === true && (
                            <CheckCircle className="h-5 w-5 text-green-600 ml-2" />
                          )}
                        </div>
                        <div className={`flex items-center p-3 rounded-lg border-2 ${
                          question.correct === false 
                            ? 'border-green-500 bg-green-50' 
                            : 'border-gray-200 bg-white'
                        }`}>
                          <span className="mr-3 font-medium text-gray-600">B.</span>
                          <span className="flex-1">False</span>
                          {question.correct === false && (
                            <CheckCircle className="h-5 w-5 text-green-600 ml-2" />
                          )}
                        </div>
                      </div>
                    ) : null}
                  </div>

                  {/* Explanation */}
                  {question.explanation && (
                    <div className="mt-4 p-4 bg-blue-50 border-l-4 border-blue-400 rounded-r-lg">
                      <div className="flex items-start">
                        <HelpCircle className="h-5 w-5 text-blue-600 mr-2 mt-0.5 flex-shrink-0" />
                        <div>
                          <h4 className="font-medium text-blue-800 mb-1">Explanation</h4>
                          <p className="text-blue-700 leading-relaxed">{question.explanation}</p>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-8">
              <div className="text-6xl mb-4">📝</div>
              <h3 className="text-xl font-semibold text-gray-700 mb-2">No Revision Questions</h3>
              <p className="text-gray-600">No questions were generated from the content.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default RevisionInterface;
