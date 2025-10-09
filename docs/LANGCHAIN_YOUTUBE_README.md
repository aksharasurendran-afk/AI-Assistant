# LangChain YouTube Transcript Processing

## Overview

The AI assistant now includes enhanced YouTube transcript processing capabilities using LangChain's `YoutubeLoader`. This provides advanced features like chunked transcripts with timestamps, multi-language support, and automatic translation.

## Features

### ✨ Core Capabilities

- **Multi-format Support**: Text transcripts or chunked transcripts with timestamps
- **Language Preferences**: Prioritized language selection with fallbacks
- **Automatic Translation**: Translate transcripts to your preferred language
- **Video Metadata**: Rich video information including views, duration, author
- **Fallback Processing**: Automatic fallback to enhanced processor if LangChain fails
- **Timestamp Chunks**: Split long videos into manageable time-based segments

### 🔧 Implementation Details

The system uses three layers of YouTube processing:

1. **LangChain YoutubeLoader** (Primary) - Advanced transcript features
2. **Enhanced YouTube Processor** (Fallback) - API-based processing with Whisper
3. **Basic YouTube Transcript API** (Final Fallback) - Simple transcript extraction

## API Endpoints

### Basic YouTube Processing

```http
POST /content/process
Content-Type: application/json

{
    "url": "https://www.youtube.com/watch?v=VIDEO_ID"
}
```

### Advanced YouTube Processing (New)

```http
POST /content/youtube-advanced  
Content-Type: application/json

{
    "url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "add_video_info": true,
    "language_preferences": ["en", "es", "fr"],
    "translation_language": "en",
    "transcript_format": "chunks",
    "chunk_size_seconds": 120
}
```

#### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `url` | string | **required** | YouTube video URL |
| `add_video_info` | boolean | `true` | Include video metadata (views, author, etc.) |
| `language_preferences` | array | `["en", "id"]` | Preferred languages in priority order |
| `translation_language` | string | `null` | Target language for translation |
| `transcript_format` | string | `"text"` | `"text"` for continuous or `"chunks"` for timestamped |
| `chunk_size_seconds` | integer | `120` | Size of each chunk in seconds |

## Usage Examples

### 1. Basic YouTube Processing

```python
from backend.app.services.langchain_youtube_processor import LangChainYouTubeProcessor

processor = LangChainYouTubeProcessor()

result = processor.process_youtube_url("https://www.youtube.com/watch?v=QsYGlZkevEg")

print(f"Title: {result['title']}")
print(f"Transcript: {result['transcript'][:100]}...")
```

### 2. Chunked Transcript with Timestamps

```python
result = processor.get_chunked_transcript(
    url="https://www.youtube.com/watch?v=TKCMw0utiak",
    chunk_size_seconds=30,
    add_video_info=True
)

# Access chunk information
chunks = result['metadata']['chunks']
for i, chunk in enumerate(chunks):
    print(f"Chunk {i+1}: {chunk['start_time']}s - {chunk['content'][:50]}...")
```

### 3. Multi-language with Translation

```python
result = processor.get_translated_transcript(
    url="https://www.youtube.com/watch?v=VIDEO_ID",
    target_language="en",
    source_languages=["es", "fr", "de"]  # Try Spanish, French, German first
)
```

### 4. Configuration Builder Pattern

```python
from backend.app.services.langchain_youtube_processor import YouTubeTranscriptOptions

options = (YouTubeTranscriptOptions()
          .with_chunks(chunk_size_seconds=60)
          .with_languages(["en", "de", "fr"])
          .with_translation("en")
          .without_video_info())

# Use options with processor...
```

## Response Format

### Standard Response

```json
{
    "content_type": "youtube",
    "title": "Video Title",
    "description": "Video description...",
    "transcript": "Full video transcript...",
    "url": "https://www.youtube.com/watch?v=VIDEO_ID",
    "metadata": {
        "video_id": "VIDEO_ID",
        "source": "https://www.youtube.com/watch?v=VIDEO_ID",
        "author": "Channel Name",
        "length": 1200,
        "view_count": 50000,
        "publish_date": "2023-01-01",
        "transcript_format": "text",
        "language_code": "en"
    }
}
```

### Chunked Response

```json
{
    "content_type": "youtube",
    "title": "Video Title",
    "transcript": "Combined transcript from all chunks...",
    "metadata": {
        "transcript_format": "chunks",
        "chunk_count": 25,
        "chunks": [
            {
                "chunk_index": 0,
                "start_time": 0,
                "content": "First 30 seconds of video...",
                "chunk_url": "https://www.youtube.com/watch?v=VIDEO_ID&t=0s"
            },
            {
                "chunk_index": 1,
                "start_time": 30,
                "content": "Next 30 seconds...",
                "chunk_url": "https://www.youtube.com/watch?v=VIDEO_ID&t=30s"
            }
        ]
    }
}
```

## Supported Languages

The system supports all languages available in YouTube's transcript system:

- **Primary**: English (`en`), Spanish (`es`), French (`fr`), German (`de`)
- **Asian**: Japanese (`ja`), Korean (`ko`), Chinese (`zh`), Indonesian (`id`)
- **European**: Italian (`it`), Portuguese (`pt`), Russian (`ru`), Dutch (`nl`)
- **And many more...**

## Error Handling

The system provides graceful fallbacks:

1. **LangChain fails** → Falls back to Enhanced Processor
2. **No official transcripts** → Attempts audio download + Whisper transcription
3. **Video unavailable** → Clear error message with suggestions
4. **Bot detection** → Guidance for manual transcript extraction

## Configuration

### Environment Variables

```bash
# YouTube Data API (optional for enhanced metadata)
YOUTUBE_API_KEY=your_api_key_here

# Whisper settings for fallback transcription
WHISPER_MODEL_SIZE=medium
WHISPER_COMPUTE_TYPE=int8
WHISPER_DEVICE=cpu
```

### Default Settings

```python
# Default language preferences
DEFAULT_LANGUAGES = ["en", "id"]  # English first, Indonesian fallback

# Default chunk size for timestamped transcripts
DEFAULT_CHUNK_SIZE = 120  # seconds (2 minutes)

# Default transcript format
DEFAULT_FORMAT = "text"  # or "chunks"
```

## Performance Considerations

### Transcript Formats

- **Text format**: Fastest, good for search and general analysis
- **Chunked format**: Slower but provides timing information for navigation

### Language Processing

- **Single language**: Fastest processing
- **Multiple languages**: Tries each in order until successful
- **Translation**: Additional processing time for translation

### Video Length Impact

| Video Length | Processing Time | Recommended Format |
|-------------|----------------|-------------------|
| < 10 minutes | < 5 seconds | Text |
| 10-60 minutes | 5-15 seconds | Text or small chunks |
| > 60 minutes | 15-30 seconds | Chunked (120s chunks) |

## Testing

Run the test suite to verify functionality:

```bash
python3 test_langchain_youtube.py
```

The test covers:
- ✅ Basic YouTube processing
- ✅ Chunked transcript with timestamps  
- ✅ Language preferences
- ✅ Configuration builder pattern
- ✅ API endpoint examples

## Integration Points

### Database Storage

Processed YouTube content is stored with enhanced metadata:

```sql
-- content_metadata column includes:
{
    "processing_method": "langchain_advanced",
    "transcript_format": "chunks",
    "language_preferences": ["en", "es"],
    "chunk_count": 25,
    "chunks": [...],
    "video_id": "VIDEO_ID",
    "author": "Channel Name",
    "view_count": 50000
}
```

### Vector Database

Transcripts are automatically indexed for semantic search:

- **Text format**: Single large chunk
- **Chunked format**: Multiple smaller chunks with timestamp metadata

### Chat Integration

The processed YouTube content integrates seamlessly with the chat system:

- **RAG Search**: Find relevant video segments
- **Agent Mode**: Combine video content with web search
- **Contextual Responses**: Reference specific video timestamps

## Troubleshooting

### Common Issues

**"No transcript available"**
- Video may not have captions enabled
- Try different language preferences
- Check if video is publicly accessible

**"LangChain processing failed"**  
- System automatically falls back to enhanced processor
- Check internet connection
- Verify YouTube URL format

**"Bot detection"**
- YouTube may block automated access
- Try manual transcript copy/paste
- Use different video or wait before retrying

### Debug Mode

Enable debug logging for detailed processing information:

```python
import logging
logging.basicConfig(level=logging.DEBUG)

processor = LangChainYouTubeProcessor()
# Processing will show detailed logs
```

## Future Enhancements

### Planned Features

- **Batch Processing**: Process multiple YouTube URLs simultaneously
- **Playlist Support**: Extract transcripts from entire playlists
- **Speaker Identification**: Distinguish between different speakers
- **Topic Segmentation**: Automatically identify topic changes
- **Summary Generation**: AI-powered chapter summaries

### API Versioning

Current implementation uses `/content/youtube-advanced`. Future versions will maintain backward compatibility while adding new features.

---

## Quick Start

1. **Basic Usage**: Use existing `/content/process` endpoint for simple transcript extraction
2. **Advanced Features**: Use `/content/youtube-advanced` for chunked transcripts, translations, and enhanced metadata
3. **Custom Processing**: Import `LangChainYouTubeProcessor` directly for programmatic access

The LangChain YouTube processor provides a powerful foundation for extracting and analyzing video content with rich metadata and flexible formatting options.