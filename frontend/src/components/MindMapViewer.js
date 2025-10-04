import React from 'react';
import { X, Download } from 'lucide-react';
import { downloadMindMap } from '../utils/downloadUtils';
import toast from 'react-hot-toast';

const MindMapViewer = ({ mindmapData, onClose }) => {
  const handleDownload = () => {
    try {
      downloadMindMap(mindmapData);
      toast.success('Mind map downloaded successfully!');
    } catch (error) {
      toast.error('Failed to download mind map');
    }
  };

  const renderTreeNode = (node, level = 0, isLast = false, prefix = '') => {
    const hasChildren = node.children && node.children.length > 0;
    const isRoot = level === 0;
    
    // Determine the tree symbols
    const getSymbol = () => {
      if (isRoot) return '';
      return isLast ? '└── ' : '├── ';
    };

    const getPrefix = () => {
      if (isRoot) return '';
      return prefix + (isLast ? '    ' : '│   ');
    };

    const getLevelColor = (level) => {
      const colors = [
        'text-purple-700 font-bold text-xl', // Root
        'text-blue-700 font-semibold text-lg', // Level 1
        'text-green-700 font-medium text-base', // Level 2
        'text-orange-700 text-base', // Level 3
        'text-gray-700 text-sm', // Level 4+
      ];
      return colors[Math.min(level, colors.length - 1)];
    };

    return (
      <div key={node.id || node.label} className="font-mono">
        <div className={`flex items-start py-1 ${getLevelColor(level)}`}>
          <span className="text-gray-400 select-none whitespace-pre">
            {prefix}
          </span>
          <span className="text-gray-400 select-none">
            {getSymbol()}
          </span>
          <span className="flex-1">
            {node.label}
          </span>
        </div>
        
        {hasChildren && (
          <div>
            {node.children.map((child, index) => 
              renderTreeNode(
                child, 
                level + 1, 
                index === node.children.length - 1,
                getPrefix()
              )
            )}
          </div>
        )}
      </div>
    );
  };

  const renderFlatTree = () => {
    if (!mindmapData.nodes || mindmapData.nodes.length === 0) {
      return (
        <div className="text-center text-gray-500 py-8">
          No mind map data available
        </div>
      );
    }

    // If we have a title, use it as root, otherwise use first node
    const title = mindmapData.title || 'Mind Map';
    const nodes = mindmapData.nodes;

    return (
      <div className="space-y-2">
        {/* Root title */}
        <div className="text-purple-700 font-bold text-xl mb-4">
          {title}
        </div>
        
        {/* Render each top-level node */}
        {nodes.map((node, index) => 
          renderTreeNode(node, 1, index === nodes.length - 1)
        )}
      </div>
    );
  };


  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
      <div className="bg-white rounded-xl shadow-2xl w-full max-w-4xl max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="bg-gradient-to-r from-purple-500 to-blue-600 text-white p-4 flex-shrink-0">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-xl font-bold">Mind Map</h2>
              <p className="text-sm opacity-90">Conceptual structure and relationships</p>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={handleDownload}
                className="p-2 hover:bg-white hover:bg-opacity-20 rounded-lg transition-colors"
                title="Download mind map as text file"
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
        <div className="flex-1 overflow-auto p-6">
          <div className="bg-gray-50 rounded-lg p-6 min-h-full">
            {renderFlatTree()}
          </div>
        </div>

        {/* Footer */}
        <div className="border-t bg-gray-50 px-6 py-4 text-sm text-gray-600 flex-shrink-0">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-4">
              <span className="flex items-center">
                <span className="w-3 h-3 bg-purple-600 rounded mr-2"></span>
                Main Topic
              </span>
              <span className="flex items-center">
                <span className="w-3 h-3 bg-blue-600 rounded mr-2"></span>
                Sub-themes
              </span>
              <span className="flex items-center">
                <span className="w-3 h-3 bg-green-600 rounded mr-2"></span>
                Details
              </span>
            </div>
            <div className="text-xs">
              {mindmapData.nodes?.length || 0} main branches
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MindMapViewer;