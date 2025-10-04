import os
import shlex
import subprocess
import tempfile
import time
from typing import Tuple, Optional, Dict, Any

from faster_whisper import WhisperModel

from ..core.config import settings
from .vector_service import VectorService
from .llm_service import LLMService


class YouTubeIngestService:
    """End-to-end ingestion pipeline for YouTube URLs."""

    def __init__(self):
        self._whisper: Optional[WhisperModel] = None
        self.vector_service = VectorService()
        self.llm_service = LLMService()

    def _ensure_whisper(self) -> WhisperModel:
        if self._whisper is None:
            self._whisper = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )
        return self._whisper

    # ---------- Step 1: Download Audio (yt-dlp) ----------
    def download_audio(self, youtube_url: str) -> Tuple[str, str]:
        """Download audio as mp3; returns (file_path, title)."""
        tmpdir = tempfile.mkdtemp(prefix="yt_")
        # Use output template to capture title in filename
        output_tpl = os.path.join(tmpdir, "%(title)s.%(ext)s")
        cmd = [
            "yt-dlp",
            "-x", "--audio-format", "mp3",
            "-o", output_tpl,
            youtube_url,
        ]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"yt-dlp failed: {e.stderr.decode(errors='ignore')[:300]}")

        # Find resulting mp3 file and derive title
        mp3_files = [f for f in os.listdir(tmpdir) if f.lower().endswith(".mp3")]
        if not mp3_files:
            raise RuntimeError("Audio file not found after download")
        mp3_path = os.path.join(tmpdir, mp3_files[0])
        title = os.path.splitext(mp3_files[0])[0]
        return mp3_path, title

    # ---------- Step 2: Transcribe with Whisper ----------
    def transcribe_audio(self, file_path: str) -> str:
        model = self._ensure_whisper()
        segments, _ = model.transcribe(file_path, beam_size=5, vad_filter=True)
        transcript = " ".join(seg.text.strip() for seg in segments if seg.text)
        return transcript

    # ---------- Step 3: Generate Embedding (delegates to VectorService) ----------
    def generate_embedding(self, text: str):
        # Expose a thin wrapper if needed in future; embeddings are generated inside add_content
        return self.vector_service.embeddings.embed_query(text)

    # ---------- Step 3b: Save transcript into Qdrant ----------
    def save_transcript_to_qdrant(self, content_id: int, transcript: str, metadata: Dict[str, Any]) -> Optional[str]:
        return self.vector_service.add_content(content_id=content_id, text=transcript, metadata=metadata)

    # ---------- Step 4: Summarize with Ollama ----------
    def summarize_with_ollama(self, transcript: str) -> str:
        return self.llm_service.generate_summary(transcript, content_type="youtube")


