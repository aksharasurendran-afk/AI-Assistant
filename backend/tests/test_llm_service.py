import pytest
from unittest.mock import MagicMock, patch
from backend.app.services.llm_service import LLMService
from backend.app.core.config import settings

@pytest.fixture
def llm_service():
    with patch('backend.app.services.llm_service.LLMService._setup_llm'):
        service = LLMService()
        service.provider = "openrouter"
        return service

def test_is_ollama_memory_error(llm_service):
    assert llm_service._is_ollama_memory_error(Exception("model requires more system memory")) is True
    assert llm_service._is_ollama_memory_error(Exception("out of memory")) is True
    assert llm_service._is_ollama_memory_error(Exception("regular error")) is False

def test_get_fallback_provider(llm_service):
    with patch('backend.app.services.llm_service.settings') as mock_settings:
        mock_settings.GROQ_API_KEY = "sk-groq"
        mock_settings.OPENROUTER_API_KEY = "sk-or"
        mock_settings.GEMINI_API_KEY = "sk-gemini"

        # If current is ollama, next in fallback_order is groq
        fallback = llm_service._get_fallback_provider("ollama")
        assert fallback == "groq"

        # If groq fails, and we are looking for fallback from groq (using default fallback_providers list)
        llm_service.fallback_providers = ["openrouter", "gemini"]
        fallback = llm_service._get_fallback_provider("groq")
        assert fallback == "openrouter"

@patch('requests.post')
def test_call_with_fallback_success(mock_post, llm_service):
    # Mock successful response from first provider (openrouter)
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "OpenRouter Response"}}]
    }
    mock_post.return_value = mock_response

    result = llm_service.chat_with_context("Hello", [])
    assert result == "OpenRouter Response"
    assert mock_post.call_count == 1

@patch('requests.post')
def test_call_with_fallback_retry(mock_post, llm_service):
    # Mock failure for OpenRouter, then success for Groq
    mock_fail = MagicMock()
    mock_fail.raise_for_status.side_effect = Exception("OpenRouter Failed")

    mock_success = MagicMock()
    mock_success.status_code = 200
    mock_success.json.return_value = {
        "choices": [{"message": {"content": "Groq Response"}}]
    }

    mock_post.side_effect = [mock_fail, mock_success]

    with patch('backend.app.services.llm_service.settings') as mock_settings:
        mock_settings.LLM_PROVIDER = "openrouter"
        mock_settings.OPENROUTER_API_KEY = "sk-or"
        mock_settings.GROQ_API_KEY = "sk-groq"
        mock_settings.OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
        mock_settings.GROQ_BASE_URL = "https://api.groq.com/openai/v1"

        llm_service.provider = "openrouter"
        # We need to ensure _get_fallback_provider returns groq
        with patch.object(llm_service, '_get_fallback_provider', return_value="groq"):
            result = llm_service.chat_with_context("Hello", [])

    assert result == "Groq Response"
    assert mock_post.call_count == 2

def test_generate_flashcards_reliable_method(llm_service):
    content_chunks = [
        {"content_id": 1, "chunk_text": "Python is a programming language. It is widely used for data science."}
    ]
    flashcards = llm_service.generate_flashcards(content_chunks, count=2)
    assert len(flashcards) > 0
    assert "question" in flashcards[0]
    assert "answer" in flashcards[0]

@patch('requests.post')
def test_generate_summary_openrouter(mock_post, llm_service):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [{"message": {"content": "Summary content"}}]
    }
    mock_post.return_value = mock_response

    with patch('backend.app.services.llm_service.settings') as mock_settings:
        mock_settings.OPENROUTER_API_KEY = "sk-or"
        mock_settings.OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"

        summary = llm_service.generate_summary("Some long content", "article")
        assert summary == "Summary content"
