import pytest
from unittest.mock import MagicMock, patch
from backend.app.services.content_processor import ContentProcessor

@pytest.fixture
def content_processor():
    with patch('backend.app.services.content_processor.EnhancedYouTubeProcessor') as mock_enhanced, \
         patch('backend.app.services.content_processor.CleanLangChainYouTubeProcessor') as mock_clean:
        cp = ContentProcessor()
        # Ensure the processors are mocks
        cp.youtube_processor = mock_enhanced.return_value
        cp.langchain_youtube_processor = mock_clean.return_value
        return cp

def test_is_audio_file(content_processor):
    assert content_processor._is_audio_file("http://example.com/audio.mp3") is True
    assert content_processor._is_audio_file("http://example.com/audio.WAV") is True
    assert content_processor._is_audio_file("http://example.com/not_audio.txt") is False

def test_is_video_file(content_processor):
    assert content_processor._is_video_file("http://example.com/video.mp4") is True
    assert content_processor._is_video_file("http://example.com/video.MOV") is True
    assert content_processor._is_video_file("http://example.com/not_video.jpg") is False

def test_format_timestamp(content_processor):
    assert content_processor._format_timestamp(0) == "00:00"
    assert content_processor._format_timestamp(65) == "01:05"
    assert content_processor._format_timestamp(3600) == "60:00"

def test_format_transcript(content_processor):
    transcript_data = [
        {'start': 0.0, 'text': 'Hello world'},
        {'start': 5.5, 'text': 'Testing content processor'}
    ]
    formatted = content_processor._format_transcript(transcript_data)
    assert "[00:00] Hello world" in formatted
    assert "[00:05] Testing content processor" in formatted

@patch('backend.app.services.content_processor.ContentProcessor._process_youtube')
@patch('backend.app.services.content_processor.ContentProcessor._process_website')
def test_process_url_routing(mock_website, mock_youtube, content_processor):
    # Route to YouTube
    content_processor.process_url("https://www.youtube.com/watch?v=123")
    mock_youtube.assert_called_once()

    # Route to Website
    content_processor.process_url("https://google.com")
    mock_website.assert_called_once()

@patch('backend.app.services.enhanced_web_loader.EnhancedWebLoader.extract_content')
def test_process_website(mock_extract, content_processor):
    mock_extract.return_value = {
        "title": "Test Page",
        "content": "This is a test page content.",
        "url": "https://test.com"
    }

    result = content_processor._process_website("https://test.com")
    assert result["title"] == "Test Page"
    assert "test page content" in result["content"]

def test_process_youtube_success(content_processor):
    content_processor.youtube_processor.process_youtube_url.return_value = {
        "title": "Video Title",
        "transcript": "Video transcript"
    }

    result = content_processor._process_youtube("https://youtube.com/watch?v=123")
    assert result["title"] == "Video Title"
    content_processor.youtube_processor.process_youtube_url.assert_called_once()

def test_process_youtube_fallback(content_processor):
    # Enhanced fails with rate limit
    content_processor.youtube_processor.process_youtube_url.side_effect = Exception("Rate limit exceeded")

    # LangChain succeeds
    content_processor.langchain_youtube_processor.process_youtube_url.return_value = {
        "title": "Fallback Title",
        "transcript": "Fallback transcript"
    }

    result = content_processor._process_youtube("https://youtube.com/watch?v=123")
    assert result["title"] == "Fallback Title"
    content_processor.langchain_youtube_processor.process_youtube_url.assert_called_once()
