/**
 * Utility functions for date formatting and handling
 */

/**
 * Format a date string to local time with fallback handling
 * @param {string} dateString - ISO date string from API
 * @param {Object} options - Formatting options (optional)
 * @returns {string} Formatted date string
 */
export const formatDate = (dateString, options = {}) => {
  if (!dateString) return 'Unknown';
  
  const date = new Date(dateString);
  if (isNaN(date.getTime())) return 'Invalid date';
  
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    ...options
  };
  
  return date.toLocaleDateString('en-US', defaultOptions);
};

/**
 * Format a date for display in chat sessions and content lists
 * Uses updated_at if available, falls back to created_at
 * @param {Object} item - Object with created_at and optional updated_at
 * @returns {string} Formatted date string
 */
export const formatSessionDate = (item) => {
  const dateToFormat = item.updated_at || item.created_at;
  return formatDate(dateToFormat);
};

/**
 * Format date for content items (always uses created_at)
 * @param {Object} item - Object with created_at
 * @returns {string} Formatted date string
 */
export const formatContentDate = (item) => {
  return formatDate(item.created_at);
};

/**
 * Get a relative time string (e.g., "2 hours ago", "3 days ago")
 * @param {string} dateString - ISO date string
 * @returns {string} Relative time string
 */
export const getRelativeTime = (dateString) => {
  if (!dateString) return 'Unknown';
  
  const date = new Date(dateString);
  if (isNaN(date.getTime())) return 'Invalid date';
  
  const now = new Date();
  const diffInSeconds = Math.floor((now - date) / 1000);
  
  const intervals = [
    { label: 'year', seconds: 31536000 },
    { label: 'month', seconds: 2592000 },
    { label: 'day', seconds: 86400 },
    { label: 'hour', seconds: 3600 },
    { label: 'minute', seconds: 60 }
  ];
  
  for (const interval of intervals) {
    const count = Math.floor(diffInSeconds / interval.seconds);
    if (count >= 1) {
      return `${count} ${interval.label}${count > 1 ? 's' : ''} ago`;
    }
  }
  
  return 'Just now';
};