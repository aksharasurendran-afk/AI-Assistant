import React from 'react';
import { X, Download, Check, AlertTriangle, Lightbulb, FileText } from 'lucide-react';
import { downloadComparison } from '../utils/downloadUtils';
import toast from 'react-hot-toast';

const ComparisonReport = ({ comparisonData, onClose }) => {
  const handleDownload = () => {
    try {
      downloadComparison(comparisonData);
      toast.success('Comparison report downloaded successfully!');
    } catch (error) {
      toast.error('Failed to download comparison report');
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden">
        {/* Header */}
        <div className="bg-gradient-to-r from-orange-500 to-red-600 text-white p-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold">Content Comparison Report</h2>
              <p className="text-sm opacity-90">Similarities, differences, and unique insights</p>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={handleDownload}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
                title="Download comparison report"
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
          {comparisonData && (comparisonData.similarities?.length > 0 || comparisonData.differences?.length > 0 || comparisonData.unique_insights?.length > 0) ? (
            <div className="space-y-6">
              {/* Summary */}
              {comparisonData.summary && (
                <div className="bg-gray-50 rounded-lg p-6">
                  <div className="flex items-center space-x-2 mb-3">
                    <FileText className="h-5 w-5 text-gray-600" />
                    <h3 className="text-lg font-semibold text-gray-800">Summary</h3>
                  </div>
                  <p className="text-gray-700 leading-relaxed">{comparisonData.summary}</p>
                </div>
              )}

              {/* Similarities */}
              {comparisonData.similarities && comparisonData.similarities.length > 0 && (
                <div className="bg-green-50 rounded-lg p-6">
                  <div className="flex items-center space-x-2 mb-4">
                    <Check className="h-5 w-5 text-green-600" />
                    <h3 className="text-lg font-semibold text-green-800">Similarities</h3>
                    <span className="bg-green-200 text-green-800 text-xs font-medium px-2 py-1 rounded">
                      {comparisonData.similarities.length}
                    </span>
                  </div>
                  <div className="space-y-3">
                    {comparisonData.similarities.map((similarity, index) => (
                      <div key={index} className="flex items-start space-x-3">
                        <span className="bg-green-500 text-white rounded-full w-6 h-6 flex items-center justify-center text-sm font-medium flex-shrink-0 mt-1">
                          {index + 1}
                        </span>
                        <p className="text-green-700 leading-relaxed">{similarity}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Differences */}
              {comparisonData.differences && comparisonData.differences.length > 0 && (
                <div className="bg-yellow-50 rounded-lg p-6">
                  <div className="flex items-center space-x-2 mb-4">
                    <AlertTriangle className="h-5 w-5 text-yellow-600" />
                    <h3 className="text-lg font-semibold text-yellow-800">Key Differences</h3>
                    <span className="bg-yellow-200 text-yellow-800 text-xs font-medium px-2 py-1 rounded">
                      {comparisonData.differences.length}
                    </span>
                  </div>
                  <div className="space-y-4">
                    {comparisonData.differences.map((diff, index) => (
                      <div key={index} className="bg-white rounded-lg p-4 border-l-4 border-yellow-400">
                        {diff.topic && (
                          <h4 className="font-semibold text-gray-800 mb-3">{diff.topic}</h4>
                        )}
                        <div className="grid md:grid-cols-2 gap-4 mb-3">
                          {diff.content_1 && (
                            <div>
                              <h5 className="text-sm font-medium text-gray-600 mb-1">Content 1</h5>
                              <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded">{diff.content_1}</p>
                            </div>
                          )}
                          {diff.content_2 && (
                            <div>
                              <h5 className="text-sm font-medium text-gray-600 mb-1">Content 2</h5>
                              <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded">{diff.content_2}</p>
                            </div>
                          )}
                        </div>
                        {diff.analysis && (
                          <div className="bg-blue-50 p-3 rounded">
                            <h5 className="text-sm font-medium text-blue-800 mb-1">Analysis</h5>
                            <p className="text-sm text-blue-700">{diff.analysis}</p>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Unique Insights */}
              {comparisonData.unique_insights && comparisonData.unique_insights.length > 0 && (
                <div className="bg-purple-50 rounded-lg p-6">
                  <div className="flex items-center space-x-2 mb-4">
                    <Lightbulb className="h-5 w-5 text-purple-600" />
                    <h3 className="text-lg font-semibold text-purple-800">Unique Insights</h3>
                    <span className="bg-purple-200 text-purple-800 text-xs font-medium px-2 py-1 rounded">
                      {comparisonData.unique_insights.length}
                    </span>
                  </div>
                  <div className="space-y-3">
                    {comparisonData.unique_insights.map((insight, index) => (
                      <div key={index} className="bg-white rounded-lg p-4 border-l-4 border-purple-400">
                        <div className="flex items-center space-x-2 mb-2">
                          <span className="bg-purple-500 text-white text-xs font-medium px-2 py-1 rounded">
                            Content {insight.content_id}
                          </span>
                        </div>
                        <p className="text-gray-700 leading-relaxed">{insight.insight}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-8">
              <div className="text-6xl mb-4">📊</div>
              <h3 className="text-xl font-semibold text-gray-700 mb-2">No Comparison Data</h3>
              <p className="text-gray-600">No comparison analysis was generated from the content.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default ComparisonReport;