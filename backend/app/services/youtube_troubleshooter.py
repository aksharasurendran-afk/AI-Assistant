"""
YouTube Troubleshooter Service
Handles common YouTube processing issues and provides user-friendly solutions
"""

import re
from typing import Dict, Any, List, Optional
from urllib.parse import urlparse, parse_qs


class YouTubeTroubleshooter:
    """
    Handles YouTube processing issues and provides user-friendly error messages
    with actionable solutions
    """
    
    def __init__(self):
        self.common_issues = {
            "bot_detection": {
                "indicators": [
                    "sign in to confirm you're not a bot",
                    "this helps protect our community",
                    "bot detection"
                ],
                "message": "YouTube Bot Detection",
                "solution": """YouTube has detected automated access and is blocking requests. Here are your options:

1. **Manual Transcript Copy** (Recommended):
   - Open the YouTube video in your browser
   - Click on the transcript button (usually below the video)
   - Copy the transcript text and use the 'Manual Transcript' feature

2. **Try Again Later**:
   - YouTube may temporarily lift restrictions
   - Wait 15-30 minutes before trying again

3. **Use a Different Video**:
   - Try processing a different YouTube video
   - Some videos have better transcript availability"""
            },
            "rate_limited": {
                "indicators": [
                    "too many requests",
                    "429 client error",
                    "rate limit"
                ],
                "message": "YouTube Rate Limiting",
                "solution": """YouTube is rate limiting requests. Solutions:

1. **Wait and Retry**:
   - Wait 10-15 minutes before trying again
   - YouTube typically resets rate limits hourly

2. **Manual Transcript**:
   - Copy transcript directly from YouTube
   - Use the 'Manual Transcript' feature in the app

3. **Process Different Content**:
   - Try uploading audio files instead
   - Process other types of URLs while waiting"""
            },
            "no_transcript": {
                "indicators": [
                    "no transcript found",
                    "transcripts disabled",
                    "no captions available"
                ],
                "message": "No Transcript Available",
                "solution": """This video doesn't have transcripts available. Options:

1. **Check Video Settings**:
   - Video may not have captions enabled
   - Try a different video from the same channel

2. **Manual Upload**:
   - Download the video's audio
   - Upload the audio file directly to the app

3. **Alternative Videos**:
   - Look for similar content with captions
   - Many educational channels provide transcripts"""
            },
            "private_video": {
                "indicators": [
                    "private video",
                    "video unavailable",
                    "this video is private"
                ],
                "message": "Video Not Accessible",
                "solution": """The video is private or unavailable. Solutions:

1. **Check Video URL**:
   - Make sure the video is public
   - Verify the URL is correct

2. **Try Different Video**:
   - Use a public video from the same creator
   - Look for similar public content

3. **Contact Creator**:
   - Ask the creator to make the video public
   - Request access if it's unlisted"""
            },
            "download_failed": {
                "indicators": [
                    "failed to download",
                    "yt-dlp failed",
                    "download error"
                ],
                "message": "Download Failed",
                "solution": """Video download failed. Try these approaches:

1. **Manual Processing**:
   - Copy transcript from YouTube manually
   - Use the 'Manual Transcript' feature

2. **Audio Upload**:
   - Download audio separately using browser extensions
   - Upload the audio file to the app

3. **Different Video**:
   - Try a different video
   - Some videos have download restrictions"""
            }
        }
    
    def diagnose_error(self, error_message: str, url: str = None) -> Dict[str, Any]:
        """
        Diagnose YouTube processing error and provide solutions
        
        Args:
            error_message: The error message from processing
            url: The YouTube URL being processed (optional)
            
        Returns:
            Dictionary with diagnosis and user-friendly solutions
        """
        error_lower = error_message.lower()
        
        # Check for each known issue type
        for issue_type, issue_data in self.common_issues.items():
            for indicator in issue_data["indicators"]:
                if indicator in error_lower:
                    return {
                        "issue_type": issue_type,
                        "message": issue_data["message"],
                        "solution": issue_data["solution"],
                        "url": url,
                        "video_id": self._extract_video_id(url) if url else None,
                        "actionable": True
                    }
        
        # Generic fallback
        return {
            "issue_type": "unknown",
            "message": "YouTube Processing Error",
            "solution": self._get_generic_solution(error_message),
            "url": url,
            "video_id": self._extract_video_id(url) if url else None,
            "actionable": True
        }
    
    def _get_generic_solution(self, error_message: str) -> str:
        """Provide generic solution for unknown errors"""
        return f"""YouTube processing encountered an issue: {error_message[:200]}

**Recommended Solutions:**

1. **Manual Transcript** (Most Reliable):
   - Open the YouTube video in your browser
   - Look for the transcript/captions button
   - Copy the text and paste using 'Manual Transcript'

2. **Try Different Approach**:
   - Upload audio file directly if available
   - Try a different YouTube video
   - Use browser extensions to download audio

3. **Report Issue**:
   - If this persists, the video might have specific restrictions
   - Try again in 15-30 minutes
   - Consider using different content sources

**Alternative Options:**
- Upload audio/video files directly
- Process website URLs with text content
- Use manual text input for transcripts"""
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from YouTube URL"""
        if not url:
            return None
            
        patterns = [
            r'(?:v=|/)([0-9A-Za-z_-]{11}).*',
            r'(?:embed/)([0-9A-Za-z_-]{11})',
            r'(?:youtu\.be/)([0-9A-Za-z_-]{11})'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def get_manual_transcript_instructions(self, url: str = None) -> str:
        """Get detailed instructions for manual transcript extraction"""
        video_id = self._extract_video_id(url) if url else "VIDEO_ID"
        
        return f"""**How to Get Transcript Manually:**

1. **Open YouTube Video:**
   - Go to: {url if url else 'https://www.youtube.com/watch?v=VIDEO_ID'}
   - Make sure the video is playing

2. **Find Transcript Button:**
   - Look below the video for "Show transcript" or "..." menu
   - On mobile: Tap the "Show more" button first
   - Click on "Transcript" or "Show transcript"

3. **Copy Transcript:**
   - A panel will open with the full transcript
   - Select all text (Ctrl+A or Cmd+A)
   - Copy the text (Ctrl+C or Cmd+C)

4. **Use Manual Transcript Feature:**
   - Return to the AI assistant
   - Use the "Manual Transcript" option
   - Paste the copied transcript
   - Add the video URL and title

**Tips:**
- Some videos show timestamps - you can include or remove these
- If no transcript button appears, the video doesn't have captions
- Auto-generated captions are usually available for most videos"""
    
    def suggest_alternatives(self, url: str = None) -> List[str]:
        """Suggest alternative approaches when YouTube processing fails"""
        return [
            "**Manual Transcript**: Copy transcript directly from YouTube (most reliable)",
            "**Audio Upload**: Download audio file and upload it to the app",
            "**Different Video**: Try processing a different YouTube video", 
            "**Website Content**: Process the video's description or related articles",
            "**Browser Extensions**: Use extensions to download audio/video files",
            "**Wait and Retry**: YouTube restrictions may be temporary (try in 15-30 min)"
        ]
    
    def format_user_error(self, error_message: str, url: str = None) -> str:
        """Format error message for display to user"""
        diagnosis = self.diagnose_error(error_message, url)
        
        formatted_error = f"""## {diagnosis['message']}

{diagnosis['solution']}

---

**Alternative Options:**
"""
        
        for alternative in self.suggest_alternatives(url):
            formatted_error += f"- {alternative}\n"
        
        if url and diagnosis.get('video_id'):
            formatted_error += f"""
---
**Manual Transcript Instructions:**
{self.get_manual_transcript_instructions(url)}"""
        
        return formatted_error