import re
import requests
from langchain_community.document_loaders import WebBaseLoader
from .enhanced_web_loader import EnhancedWebLoader
from .enhanced_youtube_processor import EnhancedYouTubeProcessor
from .clean_langchain_youtube import CleanLangChainYouTubeProcessor
from youtube_transcript_api import YouTubeTranscriptApi
from pytube import YouTube
import speech_recognition as sr
from pydub import AudioSegment
from faster_whisper import WhisperModel
import tempfile
import os
from typing import Dict, Any, Optional
from urllib.parse import urlparse
from ..core.config import settings


class ContentProcessor:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        # Initialize local Whisper model lazily to avoid heavy startup cost
        self._whisper: Optional[WhisperModel] = None
        # Initialize YouTube processor (Enhanced implementation with better error handling)
        self.youtube_processor = EnhancedYouTubeProcessor()
        # Keep LangChain processor as fallback
        self.langchain_youtube_processor = CleanLangChainYouTubeProcessor()
    
    def process_url(self, url: str) -> Dict[str, Any]:
        """Process different types of URLs and extract content"""
        parsed_url = urlparse(url)
        
        if 'youtube.com' in parsed_url.netloc or 'youtu.be' in parsed_url.netloc:
            return self._process_youtube(url)
        elif self._is_audio_file(url):
            return self._process_audio(url)
        elif self._is_video_file(url):
            return self._process_video(url)
        else:
            return self._process_website(url)
    
    def _process_youtube(self, url: str) -> Dict[str, Any]:
        """Process YouTube video URL using enhanced processor with fallbacks"""
        try:
            # Try enhanced processor first
            return self.youtube_processor.process_youtube_url(url)
        except Exception as e:
            error_msg = str(e).lower()
            # If enhanced processor fails due to bot detection, try LangChain as fallback
            if any(term in error_msg for term in ['bot', 'blocked', 'rate limit', '429']):
                try:
                    print("Enhanced processor failed, trying LangChain fallback...")
                    return self.langchain_youtube_processor.process_youtube_url(url)
                except Exception as fallback_error:
                    # If both fail, provide helpful error message
                    raise Exception(
                        f"YouTube transcript access is currently blocked. "
                        f"Please use the manual transcript feature:\n\n"
                        f"1. Go to: {url}\n"
                        f"2. Click 'Transcript' button below the video\n"
                        f"3. Copy the transcript text\n"
                        f"4. Use 'Manual Transcript' option\n\n"
                        f"Enhanced processor error: {str(e)}\n"
                        f"LangChain fallback error: {str(fallback_error)}"
                    )
            else:
                # Re-raise other errors
                raise e
    
    def process_manual_youtube_transcript(self, url: str, transcript_text: str, title: str = None) -> Dict[str, Any]:
        """Process manually provided YouTube transcript"""
        return self.youtube_processor.process_manual_transcript(url, transcript_text, title)
    
    def _process_audio(self, url: str) -> Dict[str, Any]:
        """Process audio file URL"""
        try:
            # Download audio file
            response = requests.get(url)
            response.raise_for_status()
            
            # Create temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_file:
                temp_file.write(response.content)
                temp_file_path = temp_file.name
            
            try:
                # Convert to wav if needed
                audio = AudioSegment.from_file(temp_file_path)
                wav_path = temp_file_path.replace('.wav', '.wav')
                audio.export(wav_path, format="wav")
                
                # Transcribe audio using local Whisper
                transcript = self._transcribe_with_local_whisper(wav_path)
                
                # Clean up
                os.unlink(temp_file_path)
                os.unlink(wav_path)
                
                return {
                    'content_type': 'audio',
                    'title': os.path.basename(url),
                    'description': f'Audio file: {os.path.basename(url)}',
                    'transcript': transcript,
                    'metadata': {
                        'duration': len(audio) / 1000,  # Convert to seconds
                        'file_size': len(response.content)
                    }
                }
                
            except Exception as e:
                # Clean up on error
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                raise Exception(f"Error transcribing audio: {str(e)}")
                
        except Exception as e:
            raise Exception(f"Error processing audio URL: {str(e)}")

    def _process_video(self, url: str) -> Dict[str, Any]:
        """Process direct video file URL by extracting audio and transcribing"""
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            # Save video to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_video:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        temp_video.write(chunk)
                temp_video_path = temp_video.name
            try:
                # Extract audio and convert to wav
                audio = AudioSegment.from_file(temp_video_path)
                wav_path = temp_video_path.replace('.mp4', '.wav')
                audio.export(wav_path, format='wav')
                # Transcribe
                transcript = self._transcribe_with_local_whisper(wav_path)
                # Cleanup
                os.unlink(temp_video_path)
                os.unlink(wav_path)
                return {
                    'content_type': 'video',
                    'title': os.path.basename(url),
                    'description': f'Video file: {os.path.basename(url)}',
                    'transcript': transcript,
                    'metadata': {
                        'duration': len(audio) / 1000,
                        'file_size': int(response.headers.get('Content-Length', '0'))
                    }
                }
            except Exception as e:
                if os.path.exists(temp_video_path):
                    os.unlink(temp_video_path)
                raise Exception(f"Error processing video: {str(e)}")
        except Exception as e:
            raise Exception(f"Error downloading video URL: {str(e)}")
    
    def _process_website(self, url: str) -> Dict[str, Any]:
        """Process website URL with enhanced JavaScript support"""
        try:
            # Use enhanced web loader that handles both static and JavaScript content
            enhanced_loader = EnhancedWebLoader()
            result = enhanced_loader.extract_content(url)
            return result
            
        except Exception as e:
            raise Exception(f"Error processing website URL: {str(e)}")
    
    def _is_audio_file(self, url: str) -> bool:
        """Check if URL points to an audio file"""
        audio_extensions = ['.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac']
        return any(url.lower().endswith(ext) for ext in audio_extensions)
    
    def _is_video_file(self, url: str) -> bool:
        """Check if URL points to a video file"""
        video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm']
        return any(url.lower().endswith(ext) for ext in video_extensions)
    
    def _format_transcript(self, transcript_data: list) -> str:
        """Format transcript data into readable text"""
        if not transcript_data:
            return ""
        
        formatted_lines = []
        for item in transcript_data:
            timestamp = self._format_timestamp(item['start'])
            formatted_lines.append(f"[{timestamp}] {item['text']}")
        
        return '\n'.join(formatted_lines)
    
    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds into MM:SS format"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"

    def _ensure_local_whisper(self) -> WhisperModel:
        if self._whisper is None:
            self._whisper = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE
            )
        return self._whisper

    def _transcribe_with_local_whisper(self, wav_path: str) -> str:
        """Transcribe audio file with local faster-whisper model"""
        try:
            model = self._ensure_local_whisper()
            segments, info = model.transcribe(wav_path, beam_size=5, vad_filter=True)
            texts = [seg.text.strip() for seg in segments]
            return " ".join(t for t in texts if t)
        except Exception as e:
            # As a very last resort, fall back to SpeechRecognition if installed
            try:
                with sr.AudioFile(wav_path) as source:
                    audio_data = self.recognizer.record(source)
                    return self.recognizer.recognize_google(audio_data)
            except Exception:
                raise Exception(f"Local Whisper transcription failed: {str(e)}")





