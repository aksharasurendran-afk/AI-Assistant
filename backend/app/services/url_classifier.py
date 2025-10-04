import re
from urllib.parse import urlparse
from typing import Dict, Any, Optional
import requests
from langchain_community.document_loaders import WebBaseLoader
from .enhanced_web_loader import EnhancedWebLoader
from .enhanced_youtube_processor import EnhancedYouTubeProcessor
from youtube_transcript_api import YouTubeTranscriptApi
from pytube import YouTube
import speech_recognition as sr
from pydub import AudioSegment
from faster_whisper import WhisperModel
import tempfile
import os
import subprocess
from ..core.config import settings
# PDF processing imports
import PyPDF2
import pdfplumber
from io import BytesIO


class URLClassifier:
    """Classify URLs and process them based on type."""
    
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self._whisper: Optional[WhisperModel] = None
        self.youtube_processor = EnhancedYouTubeProcessor()
    
    def classify_url(self, url: str) -> str:
        """Classify URL type: youtube, audio, website, video, pdf, google_drive, or unsupported"""
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        
        # Check for unsupported platforms first
        if self._is_unsupported_platform(domain):
            return 'unsupported'
        
        # Google Drive URLs
        if self._is_google_drive_url(url):
            return 'google_drive'
        
        # YouTube URLs
        if 'youtube.com' in domain or 'youtu.be' in domain:
            return 'youtube'
        
        # PDF file URLs
        if self._is_pdf_file(url):
            return 'pdf'
        
        # Audio file URLs
        if self._is_audio_file(url):
            return 'audio'
        
        # Video file URLs
        if self._is_video_file(url):
            return 'video'
        
        # Everything else is a website
        return 'website'
    
    def _is_audio_file(self, url: str) -> bool:
        """Check if URL points to an audio file"""
        audio_extensions = ['.mp3', '.wav', '.m4a', '.aac', '.ogg', '.flac', '.mpeg']
        return any(url.lower().endswith(ext) for ext in audio_extensions)
    
    def _is_video_file(self, url: str) -> bool:
        """Check if URL points to a video file"""
        video_extensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v']
        return any(url.lower().endswith(ext) for ext in video_extensions)
    
    def _is_pdf_file(self, url: str) -> bool:
        """Check if URL points to a PDF file"""
        return url.lower().endswith('.pdf') or '/pdf/' in url.lower() or 'pdf' in url.lower().split('?')[0].split('.')[-1]
    
    def _is_google_drive_url(self, url: str) -> bool:
        """Check if URL is a Google Drive link"""
        drive_patterns = [
            r'drive\.google\.com/file/d/([a-zA-Z0-9_-]+)',
            r'drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/document/d/([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/presentation/d/([a-zA-Z0-9_-]+)'
        ]
        return any(re.search(pattern, url) for pattern in drive_patterns)
    
    def _is_unsupported_platform(self, domain: str) -> bool:
        """Check if domain is from an unsupported platform"""
        unsupported_domains = [
            'facebook.com', 'www.facebook.com', 'fb.com', 'm.facebook.com',
            'instagram.com', 'www.instagram.com',
            'twitter.com', 'www.twitter.com', 'x.com', 'www.x.com',
            'tiktok.com', 'www.tiktok.com',
            'linkedin.com', 'www.linkedin.com',
            'snapchat.com', 'www.snapchat.com',
            'discord.com', 'www.discord.com',
            'telegram.org', 'www.telegram.org', 't.me',
            'whatsapp.com', 'www.whatsapp.com', 'web.whatsapp.com',
            'pinterest.com', 'www.pinterest.com',
            'reddit.com', 'www.reddit.com',
            'twitch.tv', 'www.twitch.tv',
            'vimeo.com', 'www.vimeo.com',  # Vimeo requires special handling
            'dailymotion.com', 'www.dailymotion.com',
        ]
        return any(unsupported in domain for unsupported in unsupported_domains)
    
    def _ensure_whisper(self) -> WhisperModel:
        """Initialize Whisper model lazily"""
        if self._whisper is None:
            self._whisper = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )
        return self._whisper
    
    def process_unsupported_url(self, url: str) -> Dict[str, Any]:
        """Handle unsupported platform URLs with informative error"""
        parsed_url = urlparse(url)
        domain = parsed_url.netloc.lower()
        
        platform_names = {
            'facebook.com': 'Facebook',
            'instagram.com': 'Instagram', 
            'twitter.com': 'Twitter/X',
            'x.com': 'Twitter/X',
            'tiktok.com': 'TikTok',
            'linkedin.com': 'LinkedIn',
            'snapchat.com': 'Snapchat',
            'discord.com': 'Discord',
            'telegram.org': 'Telegram',
            't.me': 'Telegram',
            'whatsapp.com': 'WhatsApp',
            'pinterest.com': 'Pinterest',
            'reddit.com': 'Reddit',
            'twitch.tv': 'Twitch',
            'vimeo.com': 'Vimeo',
            'dailymotion.com': 'Dailymotion'
        }
        
        platform = 'Unknown platform'
        for domain_key, name in platform_names.items():
            if domain_key in domain:
                platform = name
                break
        
        raise Exception(f"Sorry, {platform} URLs are not currently supported. We currently support YouTube videos, Google Drive files, direct audio/video files, and regular websites with text content.")
    
    def process_youtube_url(self, url: str) -> Dict[str, Any]:
        """Process YouTube URL using enhanced processor"""
        return self.youtube_processor.process_youtube_url(url)
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL"""
        patterns = [
            r'(?:youtube\.com/watch\?v=|youtu\.be/)([^&\n?#]+)',
            r'youtube\.com/embed/([^&\n?#]+)',
            r'youtube\.com/v/([^&\n?#]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def _get_youtube_info_ytdlp(self, url: str) -> tuple:
        """Get YouTube video info using yt-dlp (more reliable than pytube)"""
        try:
            cmd = [
                "yt-dlp",
                "--print", "%(title)s", 
                "--print", "%(description)s",
                "--print", "%(duration)s",
                "--print", "%(uploader)s",
                "--print", "%(view_count)s",
                "--print", "%(upload_date)s",
                "--no-download",
                url,
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            lines = result.stdout.strip().split('\n')
            
            title = lines[0] if len(lines) > 0 else 'Unknown Title'
            description = lines[1] if len(lines) > 1 else ''
            duration = int(lines[2]) if len(lines) > 2 and lines[2].isdigit() else 0
            author = lines[3] if len(lines) > 3 else 'Unknown Author'
            views = int(lines[4]) if len(lines) > 4 and lines[4].isdigit() else 0
            upload_date = lines[5] if len(lines) > 5 else None
            
            metadata = {
                'duration': duration,
                'author': author,
                'views': views,
                'upload_date': upload_date
            }
            
            return title, description, metadata
            
        except subprocess.CalledProcessError as e:
            # Fallback to basic info if yt-dlp fails
            return "YouTube Video", "", {'duration': 0, 'author': 'Unknown', 'views': 0, 'upload_date': None}
        except Exception as e:
            return "YouTube Video", "", {'duration': 0, 'author': 'Unknown', 'views': 0, 'upload_date': None}
    
    def _get_youtube_captions(self, video_id: str) -> str:
        """Try to get YouTube captions"""
        try:
            transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
            if transcript_list:
                formatted_lines = []
                for item in transcript_list:
                    timestamp = self._format_timestamp(item['start'])
                    formatted_lines.append(f"[{timestamp}] {item['text']}")
                return '\n'.join(formatted_lines)
        except Exception:
            pass
        return ""
    
    def _download_and_transcribe_youtube(self, url: str) -> str:
        """Download YouTube audio and transcribe with Whisper"""
        tmpdir = None
        try:
            # Use yt-dlp to download audio
            tmpdir = tempfile.mkdtemp(prefix="yt_")
            output_tpl = os.path.join(tmpdir, "%(title)s.%(ext)s")
            cmd = [
                "yt-dlp",
                "-x", "--audio-format", "mp3",
                "-o", output_tpl,
                "--no-playlist",
                url,
            ]
            
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            
            # Find the downloaded file
            mp3_files = [f for f in os.listdir(tmpdir) if f.lower().endswith(".mp3")]
            if not mp3_files:
                raise Exception("No audio file was downloaded. The video may be unavailable, private, or region-blocked.")
            
            mp3_path = os.path.join(tmpdir, mp3_files[0])
            
            # Transcribe with Whisper
            model = self._ensure_whisper()
            segments, _ = model.transcribe(mp3_path, beam_size=5, vad_filter=True)
            transcript = " ".join(seg.text.strip() for seg in segments if seg.text)
            
            # Cleanup
            if os.path.exists(mp3_path):
                os.unlink(mp3_path)
            if os.path.exists(tmpdir):
                os.rmdir(tmpdir)
            
            return transcript
            
        except subprocess.CalledProcessError as e:
            # Handle stderr properly - it might be bytes or string
            error_msg = ''
            if e.stderr:
                if isinstance(e.stderr, bytes):
                    error_msg = e.stderr.decode('utf-8', errors='ignore')
                else:
                    error_msg = str(e.stderr)
            
            if 'ERROR: Video unavailable' in error_msg:
                raise Exception("This YouTube video is unavailable. It may be private, deleted, or region-blocked.")
            elif 'ERROR: Sign in to confirm your age' in error_msg:
                raise Exception("This YouTube video requires age verification and cannot be processed.")
            elif 'ERROR: This video is not available' in error_msg:
                raise Exception("This YouTube video is not available for download.")
            else:
                raise Exception(f"Failed to download YouTube video. Error: {error_msg[:200] if error_msg else 'Unknown yt-dlp error'}")
        except Exception as e:
            # Cleanup on error
            if tmpdir and os.path.exists(tmpdir):
                try:
                    for file in os.listdir(tmpdir):
                        os.unlink(os.path.join(tmpdir, file))
                    os.rmdir(tmpdir)
                except:
                    pass
            raise Exception(f"Failed to download and transcribe YouTube audio: {str(e)}")
    
    def process_audio_url(self, url: str) -> Dict[str, Any]:
        """Process audio URL: download and transcribe"""
        try:
            # Download audio file
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp3') as temp_file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        temp_file.write(chunk)
                temp_file_path = temp_file.name
            
            try:
                # Convert to wav for Whisper
                audio = AudioSegment.from_file(temp_file_path)
                wav_path = temp_file_path.replace('.mp3', '.wav')
                audio.export(wav_path, format="wav")
                
                # Transcribe with Whisper
                model = self._ensure_whisper()
                segments, _ = model.transcribe(wav_path, beam_size=5, vad_filter=True)
                transcript = " ".join(seg.text.strip() for seg in segments if seg.text)
                
                # Cleanup
                os.unlink(temp_file_path)
                os.unlink(wav_path)
                
                return {
                    'content_type': 'audio',
                    'title': os.path.basename(url),
                    'description': f'Audio file: {os.path.basename(url)}',
                    'transcript': transcript,
                    'metadata': {
                        'url': url,
                        'duration': len(audio) / 1000,  # Convert to seconds
                        'file_size': len(response.content)
                    }
                }
                
            except Exception as e:
                # Cleanup on error
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                raise Exception(f"Error transcribing audio: {str(e)}")
                
        except Exception as e:
            raise Exception(f"Error processing audio URL: {str(e)}")
    
    def process_video_url(self, url: str) -> Dict[str, Any]:
        """Process video URL: extract audio and transcribe"""
        try:
            # Download video file
            response = requests.get(url, stream=True)
            response.raise_for_status()
            
            # Save to temp file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as temp_file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        temp_file.write(chunk)
                temp_file_path = temp_file.name
            
            try:
                # Extract audio and convert to wav
                audio = AudioSegment.from_file(temp_file_path)
                wav_path = temp_file_path.replace('.mp4', '.wav')
                audio.export(wav_path, format="wav")
                
                # Transcribe with Whisper
                model = self._ensure_whisper()
                segments, _ = model.transcribe(wav_path, beam_size=5, vad_filter=True)
                transcript = " ".join(seg.text.strip() for seg in segments if seg.text)
                
                # Cleanup
                os.unlink(temp_file_path)
                os.unlink(wav_path)
                
                return {
                    'content_type': 'video',
                    'title': os.path.basename(url),
                    'description': f'Video file: {os.path.basename(url)}',
                    'transcript': transcript,
                    'metadata': {
                        'url': url,
                        'duration': len(audio) / 1000,
                        'file_size': len(response.content)
                    }
                }
                
            except Exception as e:
                # Cleanup on error
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                raise Exception(f"Error transcribing video: {str(e)}")
                
        except Exception as e:
            raise Exception(f"Error processing video URL: {str(e)}")
    
    def process_google_drive_url(self, url: str) -> Dict[str, Any]:
        """Process Google Drive URLs (files, docs, sheets, etc.)"""
        try:
            # Extract file ID from Google Drive URL
            file_id = self._extract_drive_file_id(url)
            if not file_id:
                raise Exception("Could not extract file ID from Google Drive URL")
            
            # Determine the file type and create appropriate download URL
            drive_info = self._get_drive_file_info(url, file_id)
            
            # Create direct download URL
            if 'docs.google.com/document' in url:
                # Google Docs - export as plain text
                download_url = f"https://docs.google.com/document/d/{file_id}/export?format=txt"
                return self._process_drive_document(download_url, drive_info)
            elif 'docs.google.com/spreadsheets' in url:
                # Google Sheets - export as CSV
                download_url = f"https://docs.google.com/spreadsheets/d/{file_id}/export?format=csv"
                return self._process_drive_document(download_url, drive_info)
            elif 'drive.google.com' in url:
                # Google Drive file - try to download directly
                download_url = f"https://drive.google.com/uc?export=download&id={file_id}"
                return self._process_drive_file(download_url, drive_info, url)
            else:
                raise Exception("Unsupported Google Drive URL format")
                
        except Exception as e:
            raise Exception(f"Error processing Google Drive URL: {str(e)}")
    
    def _detect_file_type_by_signature(self, content: bytes, content_type: str) -> str:
        """Detect file type by examining the content signature/magic bytes"""
        if not content:
            return 'unknown'
        
        # Check for PDF signature
        if content.startswith(b'%PDF'):
            return 'pdf'
        
        # Check for common audio signatures
        audio_signatures = [
            b'ID3',      # MP3 with ID3 tag
            b'\xff\xfb', # MP3
            b'\xff\xf3', # MP3
            b'\xff\xf2', # MP3
            b'RIFF',     # WAV (RIFF header)
            b'ftyp',     # MP4/M4A (at offset 4)
            b'OggS',     # OGG
        ]
        
        for sig in audio_signatures:
            if content.startswith(sig) or sig in content[:12]:
                return 'audio'
        
        # Check for common video signatures
        video_signatures = [
            b'\x00\x00\x00\x18ftypmp4',  # MP4
            b'\x00\x00\x00\x14ftypqt',   # QuickTime
            b'RIFF',  # AVI (RIFF header, but need to check for AVI specifically)
            b'\x1a\x45\xdf\xa3',         # MKV/WEBM
        ]
        
        for sig in video_signatures:
            if content.startswith(sig):
                return 'video'
        
        # Special case for AVI (RIFF format but with AVI identifier)
        if content.startswith(b'RIFF') and b'AVI ' in content[:12]:
            return 'video'
        
        # Check content-type as fallback
        if 'audio/' in content_type:
            return 'audio'
        elif 'video/' in content_type:
            return 'video'
        elif 'pdf' in content_type:
            return 'pdf'
        
        return 'text'
    
    def _extract_drive_file_id(self, url: str) -> Optional[str]:
        """Extract file ID from Google Drive URL"""
        patterns = [
            r'drive\.google\.com/file/d/([a-zA-Z0-9_-]+)',
            r'drive\.google\.com/open\?id=([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/document/d/([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/spreadsheets/d/([a-zA-Z0-9_-]+)',
            r'docs\.google\.com/presentation/d/([a-zA-Z0-9_-]+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def _get_drive_file_info(self, url: str, file_id: str) -> Dict[str, str]:
        """Get basic info about the Google Drive file"""
        if 'docs.google.com/document' in url:
            return {
                'type': 'document',
                'title': 'Google Document',
                'description': f'Google Docs document (ID: {file_id})'
            }
        elif 'docs.google.com/spreadsheets' in url:
            return {
                'type': 'spreadsheet', 
                'title': 'Google Spreadsheet',
                'description': f'Google Sheets spreadsheet (ID: {file_id})'
            }
        else:
            return {
                'type': 'file',
                'title': 'Google Drive File',
                'description': f'Google Drive file (ID: {file_id})'
            }
    
    def _process_drive_document(self, download_url: str, drive_info: Dict[str, str]) -> Dict[str, Any]:
        """Process Google Docs/Sheets as text content"""
        try:
            response = requests.get(download_url, timeout=30)
            response.raise_for_status()
            
            # Get the text content
            content = response.text.strip()
            if not content:
                raise Exception("Document appears to be empty or access is restricted")
            
            return {
                'content_type': 'google_drive_document',
                'title': drive_info['title'],
                'description': drive_info['description'],
                'transcript': content,  # Use transcript field for text content
                'metadata': {
                    'document_type': drive_info['type'],
                    'url': download_url,
                    'content_length': len(content)
                }
            }
            
        except requests.RequestException as e:
            if e.response and e.response.status_code == 403:
                raise Exception("Access denied. Please make sure the Google Drive file is publicly accessible or shared with 'Anyone with the link can view'.")
            else:
                raise Exception(f"Failed to download document: {str(e)}")
    
    def _process_drive_file(self, download_url: str, drive_info: Dict[str, str], original_url: str) -> Dict[str, Any]:
        """Process Google Drive files (audio, video, PDF, etc.)"""
        try:
            # First, try to get file info without downloading
            response = requests.head(download_url, allow_redirects=True, timeout=10)
            
            if response.status_code == 403:
                raise Exception("Access denied. Please make sure the Google Drive file is publicly accessible or shared with 'Anyone with the link can view'.")
            
            content_type = response.headers.get('content-type', '').lower()
            
            # Download a small portion to check file signature
            # This is necessary because Google Drive often returns generic content-types
            response = requests.get(download_url, stream=True, timeout=30)
            response.raise_for_status()
            
            # Read first chunk to detect file type by signature
            first_chunk = b''
            for chunk in response.iter_content(chunk_size=1024):
                first_chunk = chunk
                break
            
            # Check file signature to determine actual file type
            actual_file_type = self._detect_file_type_by_signature(first_chunk, content_type)
            
            if actual_file_type == 'pdf':
                # Process as PDF - download the full content
                full_content = first_chunk
                for chunk in response.iter_content(chunk_size=8192):
                    full_content += chunk
                
                # Extract text from PDF
                pdf_text = self._extract_pdf_text(full_content)
                
                if not pdf_text or len(pdf_text.strip()) < 50:
                    raise Exception("PDF appears to be empty or contains no extractable text (might be image-based)")
                
                # Extract title from content
                title = self._extract_pdf_title(original_url, pdf_text)
                
                return {
                    'content_type': 'pdf',
                    'title': title,
                    'description': f'PDF document from Google Drive',
                    'transcript': pdf_text,
                    'metadata': {
                        'url': original_url,
                        'content_length': len(pdf_text),
                        'file_size': len(full_content),
                        'source': 'google_drive',
                        'extraction_method': 'pdf_processing'
                    }
                }
                
            elif actual_file_type in ['audio', 'video']:
                # Reset the response to download the full media file
                return self._download_and_transcribe_drive_media(download_url, drive_info, actual_file_type)
            else:
                # Try to process as text/document
                try:
                    # Get full content
                    full_content = first_chunk
                    for chunk in response.iter_content(chunk_size=8192):
                        full_content += chunk
                    
                    # Try to decode as text
                    content = full_content.decode('utf-8').strip()
                    
                    return {
                        'content_type': 'google_drive_file',
                        'title': drive_info['title'],
                        'description': drive_info['description'],
                        'transcript': content,
                        'metadata': {
                            'file_type': content_type,
                            'url': original_url,
                            'content_length': len(content)
                        }
                    }
                except UnicodeDecodeError:
                    raise Exception("File appears to be binary and cannot be processed as text. Please ensure it's a text document, audio file, video file, or PDF.")
            
        except Exception as e:
            raise Exception(f"Error processing Google Drive file: {str(e)}")
    
    def _download_and_transcribe_drive_media(self, download_url: str, drive_info: Dict[str, str], content_type: str) -> Dict[str, Any]:
        """Download and transcribe audio/video from Google Drive"""
        try:
            # Download the media file
            response = requests.get(download_url, stream=True, timeout=60)
            response.raise_for_status()
            
            # Determine file extension based on content type
            if 'audio/' in content_type:
                suffix = '.mp3' if 'mp3' in content_type else '.wav' if 'wav' in content_type else '.m4a'
                media_type = 'audio'
            else:  # video
                suffix = '.mp4' if 'mp4' in content_type else '.mov' if 'mov' in content_type else '.avi'
                media_type = 'video'
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        temp_file.write(chunk)
                temp_file_path = temp_file.name
            
            try:
                # Extract audio and transcribe
                audio = AudioSegment.from_file(temp_file_path)
                wav_path = temp_file_path.replace(suffix, '.wav')
                audio.export(wav_path, format="wav")
                
                # Transcribe with Whisper
                model = self._ensure_whisper()
                segments, _ = model.transcribe(wav_path, beam_size=5, vad_filter=True)
                transcript = " ".join(seg.text.strip() for seg in segments if seg.text)
                
                if not transcript:
                    raise Exception("No speech detected in the media file")
                
                # Cleanup
                os.unlink(temp_file_path)
                os.unlink(wav_path)
                
                # Get file size from headers instead of consuming content
                file_size = int(response.headers.get('content-length', 0))
                
                return {
                    'content_type': f'google_drive_{media_type}',
                    'title': drive_info['title'],
                    'description': f"Google Drive {media_type} file",
                    'transcript': transcript,
                    'metadata': {
                        'media_type': media_type,
                        'content_type': content_type,
                        'duration': len(audio) / 1000,  # Convert to seconds
                        'file_size': file_size
                    }
                }
                
            except Exception as e:
                # Cleanup on error
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
                if 'wav_path' in locals() and os.path.exists(wav_path):
                    os.unlink(wav_path)
                raise Exception(f"Error transcribing media: {str(e)}")
                
        except Exception as e:
            raise Exception(f"Error downloading Google Drive media: {str(e)}")
    
    def process_pdf_url(self, url: str) -> Dict[str, Any]:
        """Process PDF URL: download and extract text content"""
        try:
            # Download PDF file
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Check if response is actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'pdf' not in content_type and not url.lower().endswith('.pdf'):
                # Try to detect PDF by content
                if not response.content.startswith(b'%PDF'):
                    raise Exception("URL does not point to a valid PDF file")
            
            # Extract text from PDF using multiple methods for best results
            pdf_text = self._extract_pdf_text(response.content)
            
            if not pdf_text or len(pdf_text.strip()) < 50:
                raise Exception("PDF appears to be empty or contains no extractable text (might be image-based)")
            
            # Extract title from URL or content
            title = self._extract_pdf_title(url, pdf_text)
            
            return {
                'content_type': 'pdf',
                'title': title,
                'description': f'PDF document from {url}',
                'transcript': pdf_text,
                'metadata': {
                    'url': url,
                    'content_length': len(pdf_text),
                    'file_size': len(response.content),
                    'content_type': content_type,
                    'extraction_method': 'pdf_processing'
                }
            }
            
        except requests.RequestException as e:
            if hasattr(e, 'response') and e.response and e.response.status_code == 403:
                raise Exception("Access denied. The PDF file may be protected or require authentication.")
            else:
                raise Exception(f"Error downloading PDF: {str(e)}")
        except Exception as e:
            raise Exception(f"Error processing PDF URL: {str(e)}")
    
    def _extract_pdf_text(self, pdf_content: bytes) -> str:
        """Extract text from PDF content using multiple methods"""
        text_content = ""
        
        # Method 1: Try pdfplumber (more robust for complex layouts)
        try:
            pdf_file = BytesIO(pdf_content)
            with pdfplumber.open(pdf_file) as pdf:
                pages_text = []
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        pages_text.append(page_text.strip())
                
                if pages_text:
                    text_content = '\n\n'.join(pages_text)
                    
        except Exception as e:
            print(f"pdfplumber extraction failed: {e}")
        
        # Method 2: If pdfplumber failed, try PyPDF2
        if not text_content or len(text_content.strip()) < 50:
            try:
                pdf_file = BytesIO(pdf_content)
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                
                pages_text = []
                for page in pdf_reader.pages:
                    page_text = page.extract_text()
                    if page_text:
                        pages_text.append(page_text.strip())
                
                if pages_text:
                    text_content = '\n\n'.join(pages_text)
                    
            except Exception as e:
                print(f"PyPDF2 extraction failed: {e}")
        
        # Clean and format the extracted text
        if text_content:
            text_content = self._clean_pdf_text(text_content)
        
        return text_content
    
    def _clean_pdf_text(self, text: str) -> str:
        """Clean and format extracted PDF text"""
        if not text:
            return ""
        
        # Remove excessive whitespace and normalize line breaks
        lines = []
        for line in text.split('\n'):
            line = line.strip()
            if line:
                lines.append(line)
        
        # Join lines with proper spacing
        cleaned_text = '\n'.join(lines)
        
        # Remove excessive consecutive spaces
        import re
        cleaned_text = re.sub(r' +', ' ', cleaned_text)
        
        # Remove excessive consecutive newlines
        cleaned_text = re.sub(r'\n{3,}', '\n\n', cleaned_text)
        
        return cleaned_text.strip()
    
    def _extract_pdf_title(self, url: str, content: str) -> str:
        """Extract title from PDF URL or content"""
        # Try to get title from filename in URL
        filename = os.path.basename(url)
        if filename and filename.lower().endswith('.pdf'):
            title = filename[:-4].replace('_', ' ').replace('-', ' ').title()
            if len(title) > 5:  # Valid title
                return title
        
        # Try to extract title from the first few lines of content
        if content:
            lines = content.split('\n')[:10]  # Check first 10 lines
            for line in lines:
                line = line.strip()
                # Look for a reasonable title (not too short, not too long)
                if 10 <= len(line) <= 200 and not line.lower().startswith(('page ', 'chapter ')):
                    return line
        
        return "PDF Document"
    
    def process_website_url(self, url: str) -> Dict[str, Any]:
        """Process website URL with enhanced JavaScript support"""
        try:
            # Use enhanced web loader that handles both static and JavaScript content
            enhanced_loader = EnhancedWebLoader()
            result = enhanced_loader.extract_content(url)
            return result
            
        except Exception as e:
            raise Exception(f"Error processing website URL: {str(e)}")
    
    def _format_timestamp(self, seconds: float) -> str:
        """Format seconds into MM:SS format"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def process_url(self, url: str) -> Dict[str, Any]:
        """Main entry point: classify URL and process accordingly"""
        url_type = self.classify_url(url)
        
        if url_type == 'unsupported':
            return self.process_unsupported_url(url)
        elif url_type == 'google_drive':
            return self.process_google_drive_url(url)
        elif url_type == 'youtube':
            return self.process_youtube_url(url)
        elif url_type == 'audio':
            return self.process_audio_url(url)
        elif url_type == 'pdf':
            return self.process_pdf_url(url)
        elif url_type == 'video':
            return self.process_video_url(url)
        else:  # website
            return self.process_website_url(url)
