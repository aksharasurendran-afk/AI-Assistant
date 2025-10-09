# Agentic RAG System

## Overview

The Agentic RAG (Retrieval-Augmented Generation) system is an intelligent question-answering service that follows the LangGraph tutorial pattern. It automatically decides when to use retrieval, web search, or respond directly based on the user's query.

## Architecture

### Components

1. **AgenticRAGService** - Main orchestrator following LangGraph patterns
2. **LangGraph Workflow** - State-based graph with decision nodes
3. **Tool Integration** - Retrieval and web search tools
4. **LLM Service** - Existing service for model interactions

### Workflow Nodes

```
Start → generate_query_or_respond
          ↓
      (Tool Decision)
          ↓
    If tools needed → retrieve → grade_documents
                                      ↓
                                (Relevance Check)
                                      ↓
                        If relevant → generate_answer → End
                        If not relevant → rewrite_question → (Loop back)
          ↓
    If no tools → Direct Response → End
```

### Decision Nodes

1. **generate_query_or_respond**
   - Analyzes the query for context needs
   - Decides between tool usage or direct response
   - Uses question word detection heuristics

2. **grade_documents**
   - Evaluates retrieved document relevance
   - Binary scoring: "yes" or "no"
   - Uses LLM service for grading

3. **rewrite_question**
   - Improves questions for better retrieval
   - Reformulates based on semantic intent
   - Helps when initial retrieval fails

4. **generate_answer**
   - Creates final responses using context
   - Integrates retrieved information
   - Natural language generation

## API Endpoint

### POST /content/ask

Ask questions about your content using the agentic RAG system.

#### Request Body

```json
{
  "query": "What is machine learning?",
  "content_ids": [1, 2, 3],  // Optional: limit to specific content
  "model": "gpt-4",          // Optional: specify model
  "provider": "openrouter"   // Optional: specify provider
}
```

#### Response

```json
{
  "query": "What is machine learning?",
  "answer": "Machine learning is a subset of artificial intelligence...",
  "success": true,
  "tools_used": ["tavily_web_search_tool"],
  "message_history": [
    {
      "role": "human",
      "content": "What is machine learning?"
    },
    {
      "role": "ai", 
      "content": "I'll search for relevant information..."
    }
  ],
  "metadata": {
    "content_ids_searched": [1, 2, 3],
    "model": "gpt-4",
    "provider": "openrouter"
  }
}
```

## Available Tools

### Retrieval Tools
- **retrieve_content** - Searches your uploaded content
- **content_search** - Vector-based content search

### Web Search Tools  
- **tavily_web_search_tool** - Real-time web search
- **web_search** - General web information retrieval

## Usage Examples

### Basic Query
```python
# Simple question answering
result = agentic_rag_service.process_query(
    query="What are the main benefits of renewable energy?"
)
```

### Targeted Content Search
```python
# Search specific content items
result = agentic_rag_service.process_query(
    query="Explain the key concepts from the AI video",
    content_ids=[1, 2, 3]  # Only search these content items
)
```

### Custom Model/Provider
```python
# Use specific model and provider
result = agentic_rag_service.process_query(
    query="Compare these machine learning approaches",
    model="claude-3",
    provider="anthropic"
)
```

## Configuration

The system uses your existing configuration:

```python
# In settings
LLM_PROVIDER = "openrouter"  # or "ollama", "gemini"
OPENROUTER_API_KEY = "your-key"
OPENROUTER_DEFAULT_MODEL = "openai/gpt-4o"
```

## Integration Points

### Vector Database
- Integrates with your Qdrant vector database
- Uses existing content embeddings
- Supports user-scoped search

### Authentication
- Respects user authentication
- Content access control
- Secure query processing

### Content Processing
- Works with existing content types:
  - YouTube videos
  - Uploaded audio
  - Manual transcripts
  - Web articles

## Testing

### Unit Tests
```bash
python test_agentic_rag.py
```

### API Integration Tests
```bash
python test_agentic_api.py
```

### Manual Testing
```bash
# Start backend
uvicorn app.main:app --reload

# Test with curl
curl -X POST "http://localhost:8000/content/ask" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{"query": "What is artificial intelligence?"}'
```

## Troubleshooting

### Common Issues

1. **Model Connection Errors**
   - Check LLM provider settings
   - Verify API keys
   - Ensure Ollama is running (if using local)

2. **Tool Not Found Errors**
   - Tools are dynamically loaded
   - Check agentic_retriever_tool service
   - Verify content_ids exist

3. **Vector Database Errors**
   - Ensure Qdrant is running
   - Check connection settings
   - Verify embeddings exist

### Debug Mode

Enable detailed logging by setting:
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Performance Considerations

### Response Times
- Retrieval: ~1-2 seconds
- Web search: ~3-5 seconds  
- Direct response: ~2-3 seconds
- Full workflow: ~5-10 seconds

### Optimization Tips
- Use content_ids to limit search scope
- Cache frequent queries
- Optimize vector database queries
- Consider streaming responses

## Future Enhancements

### Planned Features
1. **Advanced Tool Selection**
   - Smarter tool choice algorithms
   - Multi-tool coordination
   - Tool result fusion

2. **Conversation Memory**
   - Multi-turn conversations
   - Context retention
   - Follow-up questions

3. **Custom Tools**
   - User-defined tools
   - External API integration
   - Workflow customization

4. **Performance Improvements**
   - Response streaming
   - Parallel processing
   - Result caching

## Security

### Data Protection
- User content isolation
- Secure vector operations
- API key protection

### Access Control
- Content ownership verification
- Query authorization
- Rate limiting

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review test examples
3. Examine the workflow visualization
4. Debug with logging enabled

## Implementation Details

### Message State Management
```python
class MessagesState(TypedDict):
    messages: Annotated[list, add_messages]
```

### Graph Construction
```python
workflow = StateGraph(MessagesState)
workflow.add_node("generate_query_or_respond", node_fn)
workflow.add_conditional_edges("retrieve", grade_fn)
```

### Tool Integration
```python
tools = get_available_tools(content_ids)
workflow.add_node("retrieve", ToolNode(tools))
```

This completes the comprehensive agentic RAG system implementation following the LangGraph tutorial pattern, integrated with your existing AI assistant infrastructure.