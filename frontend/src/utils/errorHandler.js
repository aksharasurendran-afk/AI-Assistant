/**
 * Utility function to extract error messages from API responses
 * Handles both Pydantic validation errors and simple string errors
 */
export const extractErrorMessage = (error, defaultMessage = 'An error occurred') => {
  console.error('API Error:', error);
  
  if (!error.response?.data?.detail) {
    return error.message || defaultMessage;
  }
  
  const detail = error.response.data.detail;
  
  // Handle Pydantic validation errors (array format)
  if (Array.isArray(detail)) {
    return detail.map(err => {
      if (typeof err === 'object' && err.msg) {
        return err.msg;
      }
      return String(err);
    }).join(', ');
  }
  
  // Handle simple string errors
  if (typeof detail === 'string') {
    return detail;
  }
  
  // Handle object errors that might be nested
  if (typeof detail === 'object') {
    return JSON.stringify(detail);
  }
  
  return defaultMessage;
};

/**
 * Create a standardized error handler for React Query mutations
 */
export const createErrorHandler = (defaultMessage) => (error) => {
  const message = extractErrorMessage(error, defaultMessage);
  return message;
};

/**
 * Safe error display utility that ensures we never try to render objects as React children
 */
export const safeErrorDisplay = (error) => {
  if (typeof error === 'string') {
    return error;
  }
  
  if (typeof error === 'object' && error !== null) {
    // If it's an error object with a message, extract it
    if (error.message) {
      return error.message;
    }
    
    // If it's a Pydantic error object, extract the msg field
    if (error.msg) {
      return error.msg;
    }
    
    // Last resort: stringify the object
    return JSON.stringify(error);
  }
  
  return 'Unknown error';
};