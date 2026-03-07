import pytest
from unittest.mock import MagicMock, patch
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from backend.app.services.agentic_rag_service import AgenticRAGService

@pytest.fixture
def rag_service():
    with patch('backend.app.services.agentic_rag_service.LLMService') as mock_llm_class:
        mock_llm = mock_llm_class.return_value
        mock_llm.chat_with_context.return_value = "Mocked Response"
        service = AgenticRAGService()
        return service

def test_needs_retrieval_context(rag_service):
    # Factual queries should return True
    assert rag_service._needs_retrieval_context("what is machine learning", "what is machine learning") is True
    assert rag_service._needs_retrieval_context("advantages of ML", "advantages") is True

    # Simple conversational queries should return False
    assert rag_service._needs_retrieval_context("hello", "hello") is False
    assert rag_service._needs_retrieval_context("thanks", "thanks") is False

    # Complex queries should return True
    assert rag_service._needs_retrieval_context("Can you explain how transformers work in NLP?", "explain transformers") is True

def test_extract_context_topics(rag_service):
    messages = [
        HumanMessage(content="I want to learn about machine learning"),
        AIMessage(content="Machine learning is a field of AI.")
    ]
    topics = rag_service._extract_context_topics(messages)
    assert "machine learning" in topics
    assert "ai" in topics

def test_optimize_query_with_context_simple(rag_service):
    messages = [
        HumanMessage(content="What is machine learning?"),
        AIMessage(content="Machine learning is...")
    ]
    # "advantages" should be optimized using history
    optimized = rag_service._optimize_query_with_context(messages, "advantages")
    assert "advantages of machine learning" in optimized.lower()

def test_optimize_query_with_llm_fallback(rag_service):
    messages = [
        HumanMessage(content="Tell me about Python programming"),
        AIMessage(content="Python is a versatile language...")
    ]

    # Mock LLM response for query optimization
    rag_service.llm_service.chat_with_context.return_value = "best practices for Python programming"

    optimized = rag_service._optimize_query_with_context(messages, "best practices")
    # Heuristic might return "best practices of python" or LLM might return "best practices for Python programming"
    # Given the implementation, it tries heuristic first.
    assert "python" in optimized.lower()

def test_grade_documents_edge_relevant(rag_service):
    state = {
        "messages": [
            HumanMessage(content="What is machine learning?"),
            ToolMessage(content="Machine learning is a subset of AI that...", tool_call_id="1")
        ]
    }

    rag_service.llm_service.chat_with_context.return_value = "yes"
    result = rag_service._grade_documents_edge(state)
    assert result == "generate_answer"

def test_grade_documents_edge_irrelevant(rag_service):
    state = {
        "messages": [
            HumanMessage(content="What is machine learning?"),
            ToolMessage(content="The weather today is sunny.", tool_call_id="1")
        ]
    }

    rag_service.llm_service.chat_with_context.return_value = "no"
    result = rag_service._grade_documents_edge(state)
    assert result == "rewrite_question"

def test_grade_documents_edge_no_context(rag_service):
    state = {
        "messages": [
            HumanMessage(content="What is machine learning?"),
            ToolMessage(content="No context retrieved", tool_call_id="1")
        ]
    }

    result = rag_service._grade_documents_edge(state)
    assert result == "web_search"
