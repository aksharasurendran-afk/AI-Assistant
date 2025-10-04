"""
Agentic Retriever Tool
Wraps the existing vector search functionality to work with LangChain's create_retriever_tool
"""

from typing import List, Dict, Any
from langchain_core.tools import tool

from .vector_service import VectorService


# Create a global vector service instance for the tools
_vector_service = None

def get_vector_service():
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorService()
    return _vector_service


def create_content_retrieval_tool(content_ids: List[int] = None, limit: int = 5):
    """
    Create a content retrieval tool for the agentic RAG system
    
    Args:
        content_ids: List of content IDs to search within
        limit: Maximum number of results to return
    """
    
    @tool
    def retrieve_content(query: str) -> str:
        """
        Search and return information from the user's uploaded content including videos, audio files, websites, and documents. 
        Use this when the user asks questions that might be answered by their uploaded content.
        
        Args:
            query: The search query to find relevant content
            
        Returns:
            Formatted search results from uploaded content
        """
        try:
            vector_service = get_vector_service()
            
            # Use existing vector search functionality
            search_results = vector_service.search_similar(
                query=query,
                content_ids=content_ids or [],
                limit=limit
            )
            
            if not search_results:
                return "No relevant content found in uploaded materials."
            
            # Format results for the agent
            formatted_results = []
            for i, result in enumerate(search_results, 1):
                chunk_text = result.get('chunk_text', '')
                title = result.get('title', 'Unknown')
                content_type = result.get('content_type', 'unknown')
                score = result.get('score', 0)
                
                formatted_result = f"{i}. [{title}] ({content_type}, relevance: {score:.2f})\n{chunk_text[:300]}..."
                formatted_results.append(formatted_result)
            
            return "\n\n".join(formatted_results)
            
        except Exception as e:
            return f"Error retrieving content: {str(e)}"
    
    return retrieve_content


@tool
def tavily_web_search_tool(query: str) -> str:
    """
    Search the web using Tavily and return relevant information.
    Use this when the user asks questions that require current information from the internet
    or when uploaded content doesn't contain the answer.
    
    Args:
        query: The search query to look up on the web
        
    Returns:
        Formatted search results with sources
    """
    try:
        # Import here to avoid circular imports
        from .llm_service import LLMService
        
        llm_service = LLMService()
        search_result = llm_service.web_search_and_answer(query)
        
        # Format the response for the agent
        response = search_result.get('answer', 'No search results found')
        
        # Add source information
        sources = search_result.get('sources', [])
        if sources:
            response += "\n\nSources:\n"
            for i, source in enumerate(sources, 1):
                response += f"{i}. {source.get('title', 'Unknown')} - {source.get('url', '')}\n"
        
        return response
        
    except Exception as e:
        return f"Error performing web search: {str(e)}"


def get_available_tools(content_ids: List[int] = None):
    """
    Get all available tools for the agentic RAG system
    
    Args:
        content_ids: List of content IDs to search within for retrieval
        
    Returns:
        List of tools available to the agent
    """
    tools = []
    
    # Add retriever tool if we have content
    if content_ids:
        content_retrieval_tool = create_content_retrieval_tool(content_ids)
        tools.append(content_retrieval_tool)
    
    # Add web search tool  
    tools.append(tavily_web_search_tool)
    
    return tools
