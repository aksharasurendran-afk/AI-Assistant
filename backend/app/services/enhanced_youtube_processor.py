import re
import os
import tempfile
import subprocess
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse, parse_qs
from youtube_transcript_api import YouTubeTranscriptApi, TranscriptsDisabled, NoTranscriptFound
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from faster_whisper import WhisperModel
from ..core.config import settings


# Custom exceptions for better error handling
class YouTubeProcessingError(Exception):
    """Base exception for YouTube processing errors"""
    pass


class YouTubeAccessBlockedError(YouTubeProcessingError):
    """Raised when YouTube blocks access due to bot detection"""
    pass


class YouTubeUnavailableError(YouTubeProcessingError):
    """Raised when video is private, deleted, or unavailable"""
    pass


class WhisperTranscriptionError(YouTubeProcessingError):
    """Raised when Whisper transcription fails"""
    pass


class EnhancedYouTubeProcessor:
    """Enhanced YouTube processor using official APIs where possible"""
    
    def __init__(self):
        self._whisper: Optional[WhisperModel] = None
        # YouTube Data API v3 service (requires API key)
        self._youtube_service = None
        if hasattr(settings, 'YOUTUBE_API_KEY') and settings.YOUTUBE_API_KEY:
            try:
                self._youtube_service = build('youtube', 'v3', 
                                            developerKey=settings.YOUTUBE_API_KEY)
            except Exception as e:
                print(f"Warning: Could not initialize YouTube API service: {e}")
    
    def process_youtube_url(self, url: str) -> Dict[str, Any]:
        """Process YouTube URL using official APIs first, fallback methods if needed"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                raise Exception("Could not extract video ID from URL")
            
            # Step 1: Get video metadata using YouTube Data API v3 (if available)
            metadata = self._get_video_metadata(video_id)
            
            # Step 2: Try to get transcript using YouTube Transcript API
            transcript_text = self._get_transcript_with_fallbacks(video_id)
            
            # Step 3: If no transcript available, try audio download + Whisper
            if not transcript_text:
                try:
                    transcript_text = self._fallback_audio_transcription(url, video_id)
                except Exception as audio_error:
                    # If audio transcription also fails, provide helpful error message
                    error_msg = str(audio_error)
                    if "max() iterable argument is empty" in error_msg:
                        raise Exception(
                            f"YouTube transcript access is currently blocked for this video. "
                            f"The transcript is available on YouTube but cannot be accessed automatically. "
                            f"Please use the manual transcript feature:\n\n"
                            f"1. Go to the video: {url}\n"
                            f"2. Click the 'Transcript' button below the video\n"
                            f"3. Copy the transcript text\n"
                            f"4. Use the 'Manual Transcript' option in the interface\n\n"
                            f"Original error: {error_msg}"
                        )
                    else:
                        raise Exception(f"Failed to process YouTube video: {error_msg}")
            
            return {
                'content_type': 'youtube',
                'title': metadata.get('title', 'Unknown Title'),
                'description': metadata.get('description', ''),
                'transcript': transcript_text,
                'metadata': metadata
            }
            
        except Exception as e:
            raise Exception(f"Error processing YouTube URL: {str(e)}")
    
    def process_manual_transcript(self, url: str, transcript_text: str, title: str = None) -> Dict[str, Any]:
        """Process manually provided transcript for a YouTube video"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                raise Exception("Could not extract video ID from URL")
            
            # Get video metadata
            metadata = self._get_video_metadata(video_id)
            
            # Use provided title or fallback to metadata title
            final_title = title or metadata.get('title', 'YouTube Video')
            
            return {
                'content_type': 'youtube',
                'title': final_title,
                'description': metadata.get('description', ''),
                'transcript': transcript_text,
                'metadata': {
                    **metadata,
                    'transcript_source': 'manual',
                    'video_id': video_id
                }
            }
            
        except Exception as e:
            raise Exception(f"Error processing manual transcript: {str(e)}")
    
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
    
    def _get_video_metadata(self, video_id: str) -> Dict[str, Any]:
        """Get video metadata using YouTube Data API v3 or fallback methods"""
        if self._youtube_service:
            try:
                response = self._youtube_service.videos().list(
                    part='snippet,statistics,contentDetails',
                    id=video_id
                ).execute()
                
                if response['items']:
                    item = response['items'][0]
                    snippet = item['snippet']
                    statistics = item.get('statistics', {})
                    content_details = item.get('contentDetails', {})
                    
                    return {
                        'title': snippet.get('title', 'Unknown Title'),
                        'description': snippet.get('description', ''),
                        'channel': snippet.get('channelTitle', 'Unknown Channel'),
                        'published_at': snippet.get('publishedAt'),
                        'duration': self._parse_duration(content_details.get('duration', 'PT0S')),
                        'view_count': int(statistics.get('viewCount', 0)),
                        'like_count': int(statistics.get('likeCount', 0)),
                        'tags': snippet.get('tags', []),
                        'category_id': snippet.get('categoryId'),
                        'video_id': video_id
                    }
            except HttpError as e:
                print(f"YouTube API error: {e}")
            except Exception as e:
                print(f"Error getting metadata from API: {e}")
        
        # Fallback metadata
        return {
            'title': 'Unknown Title',
            'description': '',
            'channel': 'Unknown Channel',
            'published_at': None,
            'duration': 0,
            'view_count': 0,
            'like_count': 0,
            'tags': [],
            'category_id': None,
            'video_id': video_id
        }
    
    def _parse_duration(self, duration_str: str) -> int:
        """Parse ISO 8601 duration to seconds"""
        import re
        match = re.match(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?', duration_str)
        if match:
            hours = int(match.group(1) or 0)
            minutes = int(match.group(2) or 0)
            seconds = int(match.group(3) or 0)
            return hours * 3600 + minutes * 60 + seconds
        return 0
    
    def _get_transcript_with_fallbacks(self, video_id: str) -> str:
        """Try to get transcript with multiple fallback approaches"""
        transcript_approaches = [
            # Try manually created transcripts first
            lambda: self._get_transcript_by_languages(video_id, ['en']),
            # Try auto-generated transcripts
            lambda: self._get_auto_generated_transcript(video_id),
            # Try any available transcript in any language
            lambda: self._get_any_available_transcript(video_id)
        ]
        
        last_error = None
        for approach in transcript_approaches:
            try:
                transcript = approach()
                if transcript:
                    return transcript
            except Exception as e:
                last_error = str(e)
                print(f"Transcript approach failed: {e}")
                continue
        
        # If all transcript approaches failed, store the reason
        if last_error and "TranscriptsDisabled" in last_error:
            print(f"No transcripts available for video {video_id}: Transcripts disabled")
        elif last_error and "NoTranscriptFound" in last_error:
            print(f"No transcripts available for video {video_id}: No transcript found")
        elif "no element found" in last_error.lower():
            print(f"YouTube is blocking transcript access for video {video_id}: Bot detection active")
        else:
            print(f"No transcripts available for video {video_id}: {last_error}")
        
        return ""
    
    def _get_transcript_by_languages(self, video_id: str, languages: List[str]) -> str:
        """Get transcript for specific languages"""
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(
                video_id, languages=languages
            )
            return self._format_transcript(transcript_list)
        except (TranscriptsDisabled, NoTranscriptFound) as e:
            raise Exception(f"No transcript available: {e}")
    
    def _get_auto_generated_transcript(self, video_id: str) -> str:
        """Try to get auto-generated transcript"""
        try:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            # Look for auto-generated transcripts
            for transcript in transcript_list:
                if transcript.is_generated and transcript.language_code.startswith('en'):
                    transcript_data = transcript.fetch()
                    return self._format_transcript(transcript_data)
        except Exception as e:
            raise Exception(f"No auto-generated transcript: {e}")
        return ""
    
    def _get_any_available_transcript(self, video_id: str) -> str:
        """Get any available transcript, regardless of language or type"""
        try:
            transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)
            # Try to get the first available transcript
            for transcript in transcript_list:
                try:
                    transcript_data = transcript.fetch()
                    return self._format_transcript(transcript_data)
                except Exception:
                    continue
        except Exception as e:
            raise Exception(f"No transcripts available: {e}")
        return ""
    
    def _format_transcript(self, transcript_data: list) -> str:
        """Format transcript data into readable text"""
        if not transcript_data:
            return ""
        
        # For simple text output without timestamps
        texts = [item['text'].strip() for item in transcript_data if item.get('text')]
        return ' '.join(texts)
    
    def _fallback_audio_transcription(self, url: str, video_id: str) -> str:
        """Fallback to audio download and Whisper transcription"""
        try:
            # Use yt-dlp to download audio
            audio_path = self._download_audio_with_yt_dlp(url)
            if not audio_path:
                raise Exception("Failed to download audio")
            
            try:
                # Transcribe with Whisper
                transcript = self._transcribe_with_whisper(audio_path)
                return transcript
            finally:
                # Clean up audio file
                if os.path.exists(audio_path):
                    try:
                        os.unlink(audio_path)
                    except Exception:
                        pass
                        
        except Exception as e:
            error_msg = str(e)
            if "Sign in to confirm you're not a bot" in error_msg:
                raise Exception(
                    "This video is protected by YouTube's bot detection. "
                    "You can either:\n"
                    "1. Copy the transcript manually from YouTube and paste it\n"
                    "2. Download the audio file and upload it directly"
                )
            elif "Private video" in error_msg or "Video unavailable" in error_msg:
                raise Exception(
                    "This video is private or unavailable. Please ensure the video is publicly accessible."
                )
            elif "max() arg is an empty sequence" in error_msg:
                raise Exception(
                    "Audio transcription failed - no speech detected. "
                    "The video may not contain clear speech or the audio quality may be too low."
                )
            else:
                raise Exception(f"Failed to process YouTube video: {error_msg}")
    
    def _download_audio_with_yt_dlp(self, url: str) -> Optional[str]:
        """Download audio using yt-dlp with better error handling"""
        try:
            tmpdir = tempfile.mkdtemp(prefix="yt_audio_")
            output_path = os.path.join(tmpdir, "audio.%(ext)s")
            
            cmd = [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "wav",  # Use wav for better Whisper compatibility
                "--audio-quality", "0",   # Best quality
                "-o", output_path,
                "--no-playlist",
                url
            ]
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                text=True, 
                timeout=300,  # 5 minute timeout
                check=True
            )
            
            # Find the downloaded file
            audio_files = [f for f in os.listdir(tmpdir) if f.startswith("audio.")]
            if audio_files:
                return os.path.join(tmpdir, audio_files[0])
            else:
                raise Exception("No audio file found after download")
                
        except subprocess.CalledProcessError as e:
            error_msg = e.stderr if e.stderr else str(e)
            raise Exception(f"Failed to download YouTube video. Error: {error_msg}")
        except subprocess.TimeoutExpired:
            raise Exception("YouTube download timed out")
        except Exception as e:
            raise Exception(f"Audio download failed: {str(e)}")
    
    def _ensure_whisper(self) -> WhisperModel:
        """Initialize Whisper model if not already done"""
        if self._whisper is None:
            self._whisper = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )
        return self._whisper
    
    def _transcribe_with_whisper(self, audio_path: str) -> str:
        """Transcribe audio file with Whisper"""
        try:
            model = self._ensure_whisper()
            
            # Try with language detection first
            try:
                segments, info = model.transcribe(
                    audio_path,
                    beam_size=5,
                    vad_filter=True,
                    word_timestamps=False
                )
            except ValueError as e:
                if "max() iterable argument is empty" in str(e):
                    # Try with explicit language
                    try:
                        segments, info = model.transcribe(
                            audio_path,
                            language="en",  # Force English
                            beam_size=5,
                            vad_filter=True,
                            word_timestamps=False
                        )
                    except Exception as lang_error:
                        # If language-specific transcription also fails, try without VAD filter
                        segments, info = model.transcribe(
                            audio_path,
                            language="en",
                            beam_size=5,
                            vad_filter=False,  # Disable VAD filter
                            word_timestamps=False
                        )
                else:
                    raise e
            
            # Extract text from segments
            texts = []
            for segment in segments:
                if hasattr(segment, 'text') and segment.text.strip():
                    texts.append(segment.text.strip())
            
            if not texts:
                raise Exception("No speech detected in audio")
                
            return ' '.join(texts)
            
        except Exception as e:
            raise Exception(f"Whisper transcription failed: {str(e)}")