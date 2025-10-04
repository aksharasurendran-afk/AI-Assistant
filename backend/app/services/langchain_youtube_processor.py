"""
LangChain-based YouTube processor using YoutubeLoader for transcripts
Exact implementation based on the LangChain notebook examples
"""

from typing import Dict, Any, List, Optional
import re

from langchain_community.document_loaders import YoutubeLoader
from langchain_community.document_loaders.youtube import TranscriptFormat


class LangChainYouTubeProcessor:
    """
    Enhanced YouTube processor using LangChain's YoutubeLoader
    Supports multiple transcript formats and language preferences
    """
    
    def __init__(self):
        # Keep the enhanced processor for fallback scenarios
        self.fallback_processor = EnhancedYouTubeProcessor()
        # Initialize troubleshooter for better error handling
        self.troubleshooter = YouTubeTroubleshooter()
    
    def process_youtube_url(self, 
                          url: str, 
                          add_video_info: bool = True,
                          language_preferences: List[str] = None,
                          translation_language: str = None,
                          transcript_format: str = "text",
                          chunk_size_seconds: int = 120) -> Dict[str, Any]:
        """
        Process YouTube URL using LangChain YoutubeLoader with advanced options
        
        Args:
            url: YouTube URL
            add_video_info: Whether to include video metadata
            language_preferences: List of preferred languages in priority order (default: ["en"])
            translation_language: Language to translate transcript to
            transcript_format: "text" for continuous text, "chunks" for timestamped chunks
            chunk_size_seconds: Size of chunks in seconds when using chunked format
        """
        try:
            # Extract video ID for validation
            video_id = self._extract_video_id(url)
            if not video_id:
                raise ValueError("Could not extract video ID from YouTube URL")
            
            # Set default language preferences
            if language_preferences is None:
                language_preferences = ["en", "id"]  # English first, Indonesian as fallback
            
            # Try LangChain YoutubeLoader first
            try:
                result = self._process_with_langchain(
                    url=url,
                    add_video_info=add_video_info,
                    language_preferences=language_preferences,
                    translation_language=translation_language,
                    transcript_format=transcript_format,
                    chunk_size_seconds=chunk_size_seconds
                )
                
                if result and result.get('transcript'):
                    return result
                    
            except Exception as e:
                print(f"LangChain YoutubeLoader failed: {e}")
                # Fall back to enhanced processor
                
            # Fallback to the enhanced processor
            print("Falling back to enhanced YouTube processor...")
            return self.fallback_processor.process_youtube_url(url)
            
        except Exception as e:
            # Use troubleshooter to provide user-friendly error messages
            error_message = str(e)
            user_friendly_error = self.troubleshooter.format_user_error(error_message, url)
            raise Exception(user_friendly_error)
    
    def _process_with_langchain(self, 
                               url: str,
                               add_video_info: bool,
                               language_preferences: List[str],
                               translation_language: str,
                               transcript_format: str,
                               chunk_size_seconds: int) -> Dict[str, Any]:
        """Process using LangChain YoutubeLoader"""
        
        # Create loader with basic configuration
        loader_kwargs = {
            "add_video_info": add_video_info,
            "language": language_preferences,
        }
        
        # Add translation if specified
        if translation_language:
            loader_kwargs["translation"] = translation_language
        
        # Handle different transcript formats
        if transcript_format.lower() == "chunks":
            loader_kwargs["transcript_format"] = TranscriptFormat.CHUNKS
            loader_kwargs["chunk_size_seconds"] = chunk_size_seconds
        
        # Create and load documents
        loader = YoutubeLoader.from_youtube_url(url, **loader_kwargs)
        documents = loader.load()
        
        if not documents:
            raise Exception("No transcript data retrieved from YouTube")
        
        # Process the documents
        if transcript_format.lower() == "chunks":
            return self._process_chunked_documents(documents, url)
        else:
            return self._process_text_documents(documents, url)
    
    def _process_text_documents(self, documents: List, url: str) -> Dict[str, Any]:
        """Process documents in text format"""
        if not documents:
            raise Exception("No documents to process")
        
        # Usually there's one document for the full transcript
        doc = documents[0]
        transcript = doc.page_content
        metadata = doc.metadata
        
        return {
            'content_type': 'youtube',
            'title': metadata.get('title', 'Unknown YouTube Video'),
            'description': metadata.get('description', ''),
            'transcript': transcript,
            'url': url,
            'metadata': {
                'video_id': self._extract_video_id(url),
                'source': metadata.get('source', url),
                'author': metadata.get('author', 'Unknown'),
                'length': metadata.get('length'),
                'view_count': metadata.get('view_count'),
                'publish_date': metadata.get('publish_date'),
                'transcript_format': 'text',
                'language_code': metadata.get('language_code'),
                **metadata  # Include all metadata from LangChain
            }
        }
    
    def _process_chunked_documents(self, documents: List, url: str) -> Dict[str, Any]:
        """Process documents in chunked format with timestamps"""
        if not documents:
            raise Exception("No chunked documents to process")
        
        # Combine all chunks while preserving timestamp information
        full_transcript_parts = []
        chunk_metadata = []
        
        # Get basic metadata from first document
        first_doc = documents[0]
        base_metadata = first_doc.metadata.copy()
        
        for i, doc in enumerate(documents):
            content = doc.page_content
            metadata = doc.metadata
            
            # Extract timestamp information if available
            chunk_start = metadata.get('start_time', i * 120)  # Default to chunk number * chunk_size
            chunk_url = metadata.get('source', url)
            
            full_transcript_parts.append(content)
            chunk_metadata.append({
                'chunk_index': i,
                'start_time': chunk_start,
                'content': content,
                'chunk_url': chunk_url  # URL that starts at this timestamp
            })
        
        # Combine all transcript parts
        full_transcript = ' '.join(full_transcript_parts)
        
        return {
            'content_type': 'youtube',
            'title': base_metadata.get('title', 'Unknown YouTube Video'),
            'description': base_metadata.get('description', ''),
            'transcript': full_transcript,
            'url': url,
            'metadata': {
                'video_id': self._extract_video_id(url),
                'source': base_metadata.get('source', url),
                'author': base_metadata.get('author', 'Unknown'),
                'length': base_metadata.get('length'),
                'view_count': base_metadata.get('view_count'),
                'publish_date': base_metadata.get('publish_date'),
                'transcript_format': 'chunks',
                'chunk_count': len(documents),
                'chunks': chunk_metadata,  # Detailed chunk information
                'language_code': base_metadata.get('language_code'),
                **base_metadata  # Include all metadata from LangChain
            }
        }
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from various YouTube URL formats"""
        patterns = [
            r'(?:v=|\/)([0-9A-Za-z_-]{11}).*',
            r'(?:embed\/)([0-9A-Za-z_-]{11})',
            r'(?:youtu\.be\/)([0-9A-Za-z_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def get_chunked_transcript(self, 
                             url: str, 
                             chunk_size_seconds: int = 120,
                             add_video_info: bool = True,
                             language_preferences: List[str] = None) -> Dict[str, Any]:
        """Convenience method to get chunked transcript with timestamps"""
        return self.process_youtube_url(
            url=url,
            add_video_info=add_video_info,
            language_preferences=language_preferences,
            transcript_format="chunks",
            chunk_size_seconds=chunk_size_seconds
        )
    
    def get_translated_transcript(self, 
                                url: str,
                                target_language: str = "en",
                                source_languages: List[str] = None,
                                add_video_info: bool = True) -> Dict[str, Any]:
        """Convenience method to get translated transcript"""
        if source_languages is None:
            source_languages = ["en", "es", "fr", "de", "it", "pt", "ru", "ja", "ko", "zh"]
        
        return self.process_youtube_url(
            url=url,
            add_video_info=add_video_info,
            language_preferences=source_languages,
            translation_language=target_language
        )


class YouTubeTranscriptOptions:
    """Configuration options for YouTube transcript processing"""
    
    def __init__(self):
        self.add_video_info = True
        self.language_preferences = ["en", "id"]  # English first, Indonesian fallback
        self.translation_language = None
        self.transcript_format = "text"  # or "chunks"
        self.chunk_size_seconds = 120
        
    def with_chunks(self, chunk_size_seconds: int = 120):
        """Configure for chunked transcript with timestamps"""
        self.transcript_format = "chunks"
        self.chunk_size_seconds = chunk_size_seconds
        return self
        
    def with_translation(self, target_language: str):
        """Configure for translated transcript"""
        self.translation_language = target_language
        return self
        
    def with_languages(self, languages: List[str]):
        """Configure preferred languages"""
        self.language_preferences = languages
        return self
        
    def without_video_info(self):
        """Disable video metadata collection"""
        self.add_video_info = False
        return self
