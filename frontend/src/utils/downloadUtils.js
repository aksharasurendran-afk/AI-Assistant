/**
 * Utility functions for downloading content as files
 */

/**
 * Create and trigger a file download
 * @param {string} content - The text content to download
 * @param {string} filename - The filename for the download
 * @param {string} mimeType - The MIME type of the file
 */
const createDownload = (content, filename, mimeType = 'text/plain') => {
  // Create blob with the content
  const blob = new Blob([content], { type: mimeType });
  
  // Create temporary URL
  const url = URL.createObjectURL(blob);
  
  // Create temporary anchor element and trigger download
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.style.display = 'none';
  
  // Append to body, click, and remove
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  
  // Clean up the temporary URL
  URL.revokeObjectURL(url);
};

/**
 * Generate a safe filename from content title
 * @param {string} title - The original title
 * @param {string} suffix - File suffix (e.g., 'transcript', 'summary')
 * @param {string} extension - File extension (default: 'txt')
 * @returns {string} Safe filename
 */
const generateFilename = (title, suffix, extension = 'txt') => {
  // Clean the title: remove/replace unsafe characters
  const cleanTitle = (title || 'untitled')
    .toLowerCase()
    .replace(/[^a-z0-9\s-]/g, '') // Remove special characters
    .replace(/\s+/g, '_') // Replace spaces with underscores
    .replace(/_+/g, '_') // Replace multiple underscores with single
    .replace(/^_|_$/g, '') // Remove leading/trailing underscores
    .substring(0, 50); // Limit length
  
  // Add timestamp to make filename unique
  const timestamp = new Date().toISOString().split('T')[0]; // YYYY-MM-DD format
  
  return `${cleanTitle}_${suffix}_${timestamp}.${extension}`;
};

/**
 * Download transcript content as a text file
 * @param {Object} contentItem - The content item with title and other metadata
 * @param {string} transcriptText - The transcript text to download
 */
export const downloadTranscript = (contentItem, transcriptText) => {
  if (!transcriptText || transcriptText.trim() === '') {
    throw new Error('No transcript content to download');
  }
  
  // Create formatted content with metadata
  const formattedContent = createFormattedTranscript(contentItem, transcriptText);
  
  // Generate filename
  const filename = generateFilename(contentItem.title, 'transcript');
  
  // Trigger download
  createDownload(formattedContent, filename);
};

/**
 * Download summary content as a text file
 * @param {Object} contentItem - The content item with title and other metadata
 * @param {string} summaryText - The summary text to download
 */
export const downloadSummary = (contentItem, summaryText) => {
  if (!summaryText || summaryText.trim() === '') {
    throw new Error('No summary content to download');
  }
  
  // Create formatted content with metadata
  const formattedContent = createFormattedSummary(contentItem, summaryText);
  
  // Generate filename
  const filename = generateFilename(contentItem.title, 'summary');
  
  // Trigger download
  createDownload(formattedContent, filename);
};

/**
 * Create formatted transcript with metadata
 * @param {Object} contentItem - Content metadata
 * @param {string} transcriptText - Raw transcript text
 * @returns {string} Formatted transcript
 */
const createFormattedTranscript = (contentItem, transcriptText) => {
  const header = [
    '# TRANSCRIPT',
    '='.repeat(50),
    '',
    `Title: ${contentItem.title || 'Untitled'}`,
    `Type: ${contentItem.content_type}`,
    `URL: ${contentItem.url}`,
    `Generated: ${new Date().toLocaleString()}`,
    '',
    '='.repeat(50),
    ''
  ].join('\n');
  
  return header + transcriptText;
};

/**
 * Create formatted summary with metadata
 * @param {Object} contentItem - Content metadata
 * @param {string} summaryText - Raw summary text
 * @returns {string} Formatted summary
 */
const createFormattedSummary = (contentItem, summaryText) => {
  const header = [
    '# SUMMARY',
    '='.repeat(50),
    '',
    `Title: ${contentItem.title || 'Untitled'}`,
    `Type: ${contentItem.content_type}`,
    `URL: ${contentItem.url}`,
    `Generated: ${new Date().toLocaleString()}`,
    '',
    '='.repeat(50),
    ''
  ].join('\n');
  
  return header + summaryText;
};

/**
 * Download both transcript and summary as a combined file
 * @param {Object} contentItem - Content metadata
 * @param {string} transcriptText - Transcript text
 * @param {string} summaryText - Summary text
 */
export const downloadComplete = (contentItem, transcriptText, summaryText) => {
  if ((!transcriptText || transcriptText.trim() === '') && 
      (!summaryText || summaryText.trim() === '')) {
    throw new Error('No content available to download');
  }
  
  let content = '';
  
  // Add header
  const header = [
    '# COMPLETE CONTENT PACKAGE',
    '='.repeat(60),
    '',
    `Title: ${contentItem.title || 'Untitled'}`,
    `Type: ${contentItem.content_type}`,
    `URL: ${contentItem.url}`,
    `Generated: ${new Date().toLocaleString()}`,
    '',
    '='.repeat(60),
    ''
  ].join('\n');
  
  content += header;
  
  // Add summary if available
  if (summaryText && summaryText.trim() !== '') {
    content += [
      '## SUMMARY',
      '-'.repeat(40),
      '',
      summaryText,
      '',
      ''
    ].join('\n');
  }
  
  // Add transcript if available
  if (transcriptText && transcriptText.trim() !== '') {
    content += [
      '## FULL TRANSCRIPT',
      '-'.repeat(40),
      '',
      transcriptText
    ].join('\n');
  }
  
  // Generate filename
  const filename = generateFilename(contentItem.title, 'complete');
  
  // Trigger download
  createDownload(content, filename);
};

/**
 * Download flashcards as a formatted text file
 * @param {Array} flashcards - Array of flashcard objects
 */
export const downloadFlashcards = (flashcards) => {
  if (!flashcards || flashcards.length === 0) {
    throw new Error('No flashcards to download');
  }
  
  let content = '# FLASHCARDS\n';
  content += '='.repeat(50) + '\n\n';
  content += `Generated: ${new Date().toLocaleString()}\n`;
  content += `Total Cards: ${flashcards.length}\n\n`;
  content += '='.repeat(50) + '\n\n';
  
  flashcards.forEach((card, index) => {
    content += `## Card ${index + 1}${card.difficulty ? ` (${card.difficulty})` : ''}\n\n`;
    content += `**Q:** ${card.question}\n\n`;
    content += `**A:** ${card.answer}\n\n`;
    content += '-'.repeat(30) + '\n\n';
  });
  
  const filename = `flashcards_${new Date().toISOString().split('T')[0]}.txt`;
  createDownload(content, filename);
};

/**
 * Download mind map as a formatted text file
 * @param {Object} mindmapData - Mind map data object
 */
export const downloadMindMap = (mindmapData) => {
  if (!mindmapData || !mindmapData.nodes) {
    throw new Error('No mind map data to download');
  }
  
  let content = '# MIND MAP\n';
  content += '='.repeat(50) + '\n\n';
  content += `Generated: ${new Date().toLocaleString()}\n\n`;
  content += '='.repeat(50) + '\n\n';
  
  const title = mindmapData.title || 'Mind Map';
  content += title + '\n';
  
  const buildTextTree = (nodes, prefix = '') => {
    let text = '';
    nodes.forEach((node, index) => {
      const isLast = index === nodes.length - 1;
      const symbol = isLast ? '└── ' : '├── ';
      text += prefix + symbol + node.label + '\n';
      
      if (node.children && node.children.length > 0) {
        const childPrefix = prefix + (isLast ? '    ' : '│   ');
        text += buildTextTree(node.children, childPrefix);
      }
    });
    return text;
  };
  
  if (mindmapData.nodes) {
    content += buildTextTree(mindmapData.nodes);
  }
  
  const filename = `mindmap_${new Date().toISOString().split('T')[0]}.txt`;
  createDownload(content, filename);
};

/**
 * Download quiz as a formatted text file
 * @param {Object} quizData - Quiz data object
 */
export const downloadQuiz = (quizData) => {
  if (!quizData || !quizData.questions || quizData.questions.length === 0) {
    throw new Error('No quiz data to download');
  }
  
  let content = '# QUIZ\n';
  content += '='.repeat(50) + '\n\n';
  content += `Title: ${quizData.title || 'Generated Quiz'}\n`;
  content += `Generated: ${new Date().toLocaleString()}\n`;
  content += `Questions: ${quizData.questions.length}\n\n`;
  content += '='.repeat(50) + '\n\n';
  
  quizData.questions.forEach((question, index) => {
    content += `## Question ${index + 1}\n\n`;
    content += `${question.question}\n\n`;
    
    if (question.type === 'multiple_choice') {
      question.options.forEach((option, optIndex) => {
        const isCorrect = optIndex === question.correct;
        content += `${String.fromCharCode(65 + optIndex)}. ${option}${isCorrect ? ' ✓' : ''}\n`;
      });
    } else if (question.type === 'true_false') {
      content += `True ${question.correct === true ? '✓' : ''}\n`;
      content += `False ${question.correct === false ? '✓' : ''}\n`;
    }
    
    if (question.explanation) {
      content += `\n**Explanation:** ${question.explanation}\n`;
    }
    
    content += '\n' + '-'.repeat(30) + '\n\n';
  });
  
  const filename = `quiz_${new Date().toISOString().split('T')[0]}.txt`;
  createDownload(content, filename);
};

/**
 * Download comparison report as a formatted text file
 * @param {Object} comparisonData - Comparison data object
 */
export const downloadComparison = (comparisonData) => {
  if (!comparisonData) {
    throw new Error('No comparison data to download');
  }
  
  let content = '# COMPARISON REPORT\n';
  content += '='.repeat(50) + '\n\n';
  content += `Generated: ${new Date().toLocaleString()}\n\n`;
  content += '='.repeat(50) + '\n\n';
  
  if (comparisonData.summary) {
    content += '## Summary\n\n';
    content += comparisonData.summary + '\n\n';
  }
  
  if (comparisonData.similarities && comparisonData.similarities.length > 0) {
    content += '## Similarities\n\n';
    comparisonData.similarities.forEach((similarity, index) => {
      content += `${index + 1}. ${similarity}\n`;
    });
    content += '\n';
  }
  
  if (comparisonData.differences && comparisonData.differences.length > 0) {
    content += '## Differences\n\n';
    comparisonData.differences.forEach((diff, index) => {
      content += `### ${diff.topic || `Difference ${index + 1}`}\n\n`;
      if (diff.content_1) content += `**Content 1:** ${diff.content_1}\n\n`;
      if (diff.content_2) content += `**Content 2:** ${diff.content_2}\n\n`;
      if (diff.analysis) content += `**Analysis:** ${diff.analysis}\n\n`;
      content += '-'.repeat(20) + '\n\n';
    });
  }
  
  if (comparisonData.unique_insights && comparisonData.unique_insights.length > 0) {
    content += '## Unique Insights\n\n';
    comparisonData.unique_insights.forEach((insight, index) => {
      content += `**Content ${insight.content_id}:** ${insight.insight}\n\n`;
    });
  }
  
  const filename = `comparison_report_${new Date().toISOString().split('T')[0]}.txt`;
  createDownload(content, filename);
};
