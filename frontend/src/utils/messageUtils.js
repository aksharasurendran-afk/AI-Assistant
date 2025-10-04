/**
 * Utility functions for processing chat message content
 */

/**
 * Converts URLs in text to clickable HTML links
 * @param {string} text - The text content that may contain URLs
 * @returns {string} HTML string with clickable links
 */
export const convertUrlsToLinks = (text) => {
  if (!text) return '';
  
  // Regex to match URLs
  const urlRegex = /(https?:\/\/[^\s)]+)/g;
  
  // Replace URLs with clickable links
  const processedText = text.replace(urlRegex, (url) => {
    // Clean up any trailing punctuation that shouldn't be part of the URL
    const cleanUrl = url.replace(/[.,;:!?]+$/, '');
    const trailingPunc = url.slice(cleanUrl.length);
    
    return `<a href="${cleanUrl}" target="_blank" rel="noopener noreferrer" class="text-blue-600 hover:text-blue-800 underline hover:bg-blue-50 px-1 rounded transition-all duration-200">${cleanUrl}</a>${trailingPunc}`;
  });
  
  return processedText;
};

/**
 * Process message content to make it HTML-ready with clickable links
 * @param {string} content - Raw message content
 * @returns {string} Processed HTML content
 */
export const processMessageContent = (content) => {
  if (!content) return 'No content';
  
  // Convert URLs to clickable links
  let processedContent = convertUrlsToLinks(content);
  
  // Convert line breaks to HTML breaks for proper display
  processedContent = processedContent.replace(/\n/g, '<br>');
  
  return processedContent;
};

/**
 * Extract and format web sources from message content
 * @param {string} content - Message content that may contain web sources
 * @returns {Object} Object with mainContent and sources
 */
export const extractWebSources = (content) => {
  if (!content) return { mainContent: '', sources: [] };
  
  // Look for the **Web Sources:** section
  const sourcesMatch = content.match(/\*\*Web Sources:\*\*\s*([\s\S]*?)$/);
  
  if (!sourcesMatch) {
    return { 
      mainContent: content, 
      sources: [] 
    };
  }
  
  // Split content into main content and sources
  const mainContent = content.replace(/\*\*Web Sources:\*\*\s*[\s\S]*$/, '').trim();
  const sourcesText = sourcesMatch[1];
  
  // Parse individual sources
  const sourceLines = sourcesText.split('\n').filter(line => line.trim());
  const sources = sourceLines.map(line => {
    // Match pattern like: 1. [Title](URL) - markdown style
    const markdownMatch = line.match(/^\d+\.\s*\[([^\]]+)\]\(([^)]+)\)/);
    if (markdownMatch) {
      return {
        title: markdownMatch[1].trim(),
        url: markdownMatch[2].trim()
      };
    }
    
    // Match pattern like: 1. Title with URL at end
    const titleWithUrlMatch = line.match(/^\d+\.\s*(.+?)\s+(https?:\/\/[^\s]+)\s*$/);
    if (titleWithUrlMatch) {
      return {
        title: titleWithUrlMatch[1].trim(),
        url: titleWithUrlMatch[2].trim()
      };
    }
    
    // Match pattern like: 1. Title (assuming URL is at the very end or implicit)
    // This handles cases where the backend provides just titles without explicit URLs
    const titleOnlyMatch = line.match(/^\d+\.\s*(.+?)\s*$/);
    if (titleOnlyMatch) {
      const title = titleOnlyMatch[1].trim();
      // Check if the title itself contains a URL
      const urlInTitle = title.match(/(https?:\/\/[^\s]+)/);
      if (urlInTitle) {
        return {
          title: title.replace(urlInTitle[1], '').trim(),
          url: urlInTitle[1]
        };
      } else {
        // If no URL found, create a search URL (this is a fallback)
        // In your case, you might want to handle this differently
        return {
          title: title,
          url: `https://www.google.com/search?q=${encodeURIComponent(title)}`
        };
      }
    }
    
    return null;
  }).filter(Boolean);
  
  return {
    mainContent,
    sources
  };
};
