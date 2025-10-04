"""
Clean LangChain YouTube Processor
Exactly following the notebook examples provided by the user
"""

from typing import Dict, Any, List, Optional
from langchain_community.document_loaders import YoutubeLoader
from langchain_community.document_loaders.youtube import TranscriptFormat


class CleanLangChainYouTubeProcessor:
    """
    YouTube processor using LangChain YoutubeLoader exactly as shown in the notebook
    """
    
    def process_basic_youtube(self, url: str) -> Dict[str, Any]:
        """
        Basic YouTube loading without video info
        Matches: loader = YoutubeLoader.from_youtube_url("url", add_video_info=False)
        """
        loader = YoutubeLoader.from_youtube_url(url, add_video_info=False)
        documents = loader.load()
        
        if not documents:
            raise Exception("No transcript data found")
        
        doc = documents[0]
        return {
            'content_type': 'youtube',
            'title': 'YouTube Video',  # Basic mode doesn't include title
            'description': '',
            'transcript': doc.page_content,
            'metadata': doc.metadata
        }
    
    def process_with_video_info(self, url: str) -> Dict[str, Any]:
        """
        YouTube loading with video metadata
        Matches: loader = YoutubeLoader.from_youtube_url("url", add_video_info=True)
        """
        loader = YoutubeLoader.from_youtube_url(url, add_video_info=True)
        documents = loader.load()
        
        if not documents:
            raise Exception("No transcript data found")
        
        doc = documents[0]
        metadata = doc.metadata
        
        return {
            'content_type': 'youtube',
            'title': metadata.get('title', 'YouTube Video'),
            'description': metadata.get('description', ''),
            'transcript': doc.page_content,
            'metadata': metadata
        }
    
    def process_with_language_preferences(self, 
                                        url: str, 
                                        languages: List[str] = None,
                                        translation: str = None) -> Dict[str, Any]:
        """
        YouTube loading with language preferences
        Matches notebook example:
        loader = YoutubeLoader.from_youtube_url(
            url, add_video_info=True, language=["en", "id"], translation="en"
        )
        """
        if languages is None:
            languages = ["en", "id"]
        
        loader_kwargs = {
            'add_video_info': True,
            'language': languages
        }
        
        if translation:
            loader_kwargs['translation'] = translation
        
        loader = YoutubeLoader.from_youtube_url(url, **loader_kwargs)
        documents = loader.load()
        
        if not documents:
            raise Exception("No transcript data found")
        
        doc = documents[0]
        metadata = doc.metadata
        
        return {
            'content_type': 'youtube',
            'title': metadata.get('title', 'YouTube Video'),
            'description': metadata.get('description', ''),
            'transcript': doc.page_content,
            'metadata': {
                **metadata,
                'language_preferences': languages,
                'translation_language': translation
            }
        }
    
    def process_chunked_transcript(self, 
                                 url: str, 
                                 chunk_size_seconds: int = 120,
                                 add_video_info: bool = True) -> Dict[str, Any]:
        """
        Get timestamped chunks exactly like the notebook example:
        loader = YoutubeLoader.from_youtube_url(
            url,
            add_video_info=True,
            transcript_format=TranscriptFormat.CHUNKS,
            chunk_size_seconds=30,
        )
        """
        loader = YoutubeLoader.from_youtube_url(
            url,
            add_video_info=add_video_info,
            transcript_format=TranscriptFormat.CHUNKS,
            chunk_size_seconds=chunk_size_seconds,
        )
        
        documents = loader.load()
        
        if not documents:
            raise Exception("No transcript data found")
        
        # Process chunks like the notebook shows
        full_transcript_parts = []
        chunk_metadata = []
        
        # Get base metadata from first document
        base_metadata = documents[0].metadata if documents else {}
        
        # Process each chunk
        for i, doc in enumerate(documents):
            content = doc.page_content
            metadata = doc.metadata
            
            full_transcript_parts.append(content)
            
            # Extract timestamp info if available
            chunk_start = metadata.get('start_time', i * chunk_size_seconds)
            
            chunk_metadata.append({
                'chunk_index': i,
                'start_time': chunk_start,
                'content': content,
                'chunk_url': f"{url}&t={int(chunk_start)}s"  # Add timestamp to URL
            })
        
        # Combine all chunks
        full_transcript = '\\n\\n'.join(full_transcript_parts)
        
        return {
            'content_type': 'youtube',
            'title': base_metadata.get('title', 'YouTube Video'),
            'description': base_metadata.get('description', ''),
            'transcript': full_transcript,
            'metadata': {
                **base_metadata,
                'transcript_format': 'chunks',
                'chunk_count': len(documents),
                'chunk_size_seconds': chunk_size_seconds,
                'chunks': chunk_metadata
            }
        }
    
    def process_youtube_url(self, 
                          url: str, 
                          add_video_info: bool = True,
                          language: List[str] = None,
                          translation: str = None,
                          transcript_format: str = "text",
                          chunk_size_seconds: int = 120) -> Dict[str, Any]:
        """
        Main processing method that routes to the appropriate LangChain approach
        Based on the notebook examples
        """
        try:
            if transcript_format.lower() == "chunks":
                # Use chunked approach
                return self.process_chunked_transcript(
                    url=url,
                    chunk_size_seconds=chunk_size_seconds,
                    add_video_info=add_video_info
                )
            elif language or translation:
                # Use language preferences approach
                return self.process_with_language_preferences(
                    url=url,
                    languages=language,
                    translation=translation
                )
            elif add_video_info:
                # Use video info approach
                return self.process_with_video_info(url)
            else:
                # Use basic approach
                return self.process_basic_youtube(url)
                
        except Exception as e:
            error_msg = str(e).lower()
            
            # Handle YouTube rate limiting/blocking gracefully
            if any(term in error_msg for term in ['too many requests', '429', 'rate limit', 'http error 400']):
                raise Exception(
                    f"YouTube is currently blocking automated access. "
                    f"This is a temporary restriction. Please try: \\n"
                    f"1. Wait 15-30 minutes and retry\\n"
                    f"2. Copy transcript manually from YouTube\\n"
                    f"3. Upload audio file instead\\n"
                    f"\\nOriginal error: {str(e)}"
                )
            else:
                # Re-raise other errors
                raise e


# Convenience functions matching notebook examples exactly
def load_youtube_basic(url: str):
    """Basic loading like the notebook"""
    processor = CleanLangChainYouTubeProcessor()
    return processor.process_basic_youtube(url)


def load_youtube_with_info(url: str):
    """With video info like the notebook"""
    processor = CleanLangChainYouTubeProcessor()
    return processor.process_with_video_info(url)


def load_youtube_chunked(url: str, chunk_size_seconds: int = 30):
    """Chunked transcript like the notebook"""
    processor = CleanLangChainYouTubeProcessor()
    return processor.process_chunked_transcript(url, chunk_size_seconds)


def load_youtube_translated(url: str, target_language: str = "en"):
    """Translated transcript like the notebook"""
    processor = CleanLangChainYouTubeProcessor()
    return processor.process_with_language_preferences(url, ["en", "id"], target_language)