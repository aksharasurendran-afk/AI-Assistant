from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import List
import os
import tempfile
from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..models.user import User
from ..models.content import Content
from ..schemas.content import ContentCreate, ContentResponse, ManualTranscriptCreate, YouTubeAdvancedCreate
from ..services.content_processor import ContentProcessor
from ..services.vector_service import VectorService
from ..services.llm_service import LLMService
from ..services.youtube_ingest import YouTubeIngestService
from ..services.url_classifier import URLClassifier
from ..services.clean_langchain_youtube import CleanLangChainYouTubeProcessor
from ..services.youtube_troubleshooter import YouTubeTroubleshooter
from ..services.agentic_rag_service import AgenticRAGService

router = APIRouter(prefix="/content", tags=["content"])

content_processor = ContentProcessor()
vector_service = VectorService()
llm_service = LLMService()
yt_ingest = YouTubeIngestService()
url_classifier = URLClassifier()
clean_langchain_youtube_processor = CleanLangChainYouTubeProcessor()
youtube_troubleshooter = YouTubeTroubleshooter()
agentic_rag_service = AgenticRAGService()


@router.post("/process", response_model=ContentResponse)
def process_content(
    content_data: ContentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process a URL and extract content"""
    try:
        # Process the URL using the new URL classifier
        processed_data = url_classifier.process_url(content_data.url)
        
        # Create content record
        db_content = Content(
            user_id=current_user.id,
            url=content_data.url,
            content_type=processed_data['content_type'],
            title=processed_data.get('title'),
            description=processed_data.get('description'),
            transcript=processed_data.get('transcript'),
            content_metadata=processed_data.get('metadata')
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        # Add to vector database
        if processed_data.get('transcript'):
            try:
                vector_id = vector_service.add_content(
                    content_id=db_content.id,
                    text=processed_data['transcript'],
                    metadata={
                        'user_id': current_user.id,
                        'content_type': processed_data['content_type'],
                        'title': processed_data.get('title', ''),
                        'url': content_data.url
                    }
                )
                
                # Update content with vector ID
                db_content.vector_id = vector_id
                db.commit()
                db.refresh(db_content)
                print(f"Successfully added content {db_content.id} to vector database with ID: {vector_id}")
            except Exception as vector_error:
                print(f"Warning: Failed to add content {db_content.id} to vector database: {vector_error}")
                # Don't fail the entire request, just log the error
                # The content is still saved, just not searchable
        
        return db_content
        
    except Exception as e:
        error_message = str(e)
        
        # Provide better error messages for YouTube URLs
        if 'youtube.com' in content_data.url or 'youtu.be' in content_data.url:
            user_friendly_error = youtube_troubleshooter.format_user_error(error_message, content_data.url)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=user_friendly_error
            )
        
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error processing URL: {error_message}"
        )


@router.post("/youtube-advanced", response_model=ContentResponse)
def process_youtube_advanced(
    youtube_data: YouTubeAdvancedCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process YouTube URL with advanced options using LangChain YoutubeLoader"""
    try:
        # Validate that it's a YouTube URL
        if 'youtube.com' not in youtube_data.url and 'youtu.be' not in youtube_data.url:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only YouTube URLs are supported for advanced processing"
            )
        
        # Process using Clean LangChain YouTube processor with advanced options
        processed_data = clean_langchain_youtube_processor.process_youtube_url(
            url=youtube_data.url,
            add_video_info=youtube_data.add_video_info,
            language=youtube_data.language_preferences,
            translation=youtube_data.translation_language,
            transcript_format=youtube_data.transcript_format,
            chunk_size_seconds=youtube_data.chunk_size_seconds
        )
        
        if not processed_data.get('transcript'):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No transcript could be extracted from this YouTube video"
            )
        
        # Create content record
        db_content = Content(
            user_id=current_user.id,
            url=youtube_data.url,
            content_type=processed_data['content_type'],
            title=processed_data.get('title'),
            description=processed_data.get('description'),
            transcript=processed_data.get('transcript'),
            content_metadata={
                **processed_data.get('metadata', {}),
                'processing_method': 'langchain_advanced',
                'transcript_format': youtube_data.transcript_format,
                'language_preferences': youtube_data.language_preferences,
                'translation_language': youtube_data.translation_language,
                'chunk_size_seconds': youtube_data.chunk_size_seconds
            }
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        # Add to vector database
        vector_id = vector_service.add_content(
            content_id=db_content.id,
            text=processed_data['transcript'],
            metadata={
                'user_id': current_user.id,
                'content_type': processed_data['content_type'],
                'title': processed_data.get('title', ''),
                'url': youtube_data.url,
                'processing_method': 'langchain_advanced'
            }
        )
        
        # Update content with vector ID
        db_content.vector_id = vector_id
        db.commit()
        db.refresh(db_content)
        
        return db_content
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error processing YouTube URL: {str(e)}"
        )


@router.post("/manual-transcript", response_model=ContentResponse)
def process_manual_transcript(
    transcript_data: ManualTranscriptCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process manually pasted transcript for YouTube or other videos"""
    try:
        url = transcript_data.url
        title = transcript_data.title or "Manual Transcript"
        description = transcript_data.description or f"Manual transcript for {url}"
        
        # Determine content type based on URL
        content_type = "youtube" if ("youtube.com" in url or "youtu.be" in url) else "manual_transcript"
        
        # Use enhanced processor for YouTube URLs to get better metadata
        if content_type == "youtube":
            try:
                processed_data = content_processor.process_manual_youtube_transcript(
                    url=url,
                    transcript_text=transcript_data.transcript,
                    title=title
                )
                
                # Use processed data for better metadata
                metadata = processed_data.get('metadata', {})
                metadata.update({
                    "source": "manual_input",
                    "content_length": len(transcript_data.transcript),
                    "manual_entry": True
                })
                
                final_title = processed_data.get('title', title)
                final_description = processed_data.get('description', description)
                
            except Exception as e:
                print(f"Enhanced processing failed, using basic method: {e}")
                # Fallback to basic processing
                metadata = {
                    "source": "manual_input",
                    "url": url,
                    "content_length": len(transcript_data.transcript),
                    "manual_entry": True
                }
                
                # Extract video ID for metadata
                import re
                video_id = None
                if 'youtube.com/watch' in url:
                    match = re.search(r'v=([^&]+)', url)
                    video_id = match.group(1) if match else None
                elif 'youtu.be/' in url:
                    video_id = url.split('youtu.be/')[-1].split('?')[0]
                
                if video_id:
                    metadata["video_id"] = video_id
                
                final_title = title
                final_description = description
        else:
            # Non-YouTube content
            metadata = {
                "source": "manual_input",
                "url": url,
                "content_length": len(transcript_data.transcript),
                "manual_entry": True
            }
            final_title = title
            final_description = description
        
        # Create content record
        db_content = Content(
            user_id=current_user.id,
            url=url,
            content_type=content_type,
            title=final_title,
            description=final_description,
            transcript=transcript_data.transcript,
            content_metadata=metadata
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        # Add to vector database
        vector_id = vector_service.add_content(
            content_id=db_content.id,
            text=transcript_data.transcript,
            metadata={
                'user_id': current_user.id,
                'content_type': content_type,
                'title': final_title,
                'url': url,
                'source': 'manual_input'
            }
        )
        
        # Update content with vector ID
        db_content.vector_id = vector_id
        db.commit()
        db.refresh(db_content)
        
        return db_content
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Error processing manual transcript: {str(e)}"
        )


@router.post("/upload-audio", response_model=ContentResponse)
def process_uploaded_audio(
    audio_file: UploadFile = File(...),
    title: str = None,
    description: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process uploaded audio file and transcribe it"""
    try:
        # Validate file type
        if not audio_file.content_type or not audio_file.content_type.startswith('audio/'):
            # Also allow video files since they contain audio
            if not audio_file.content_type.startswith('video/'):
                raise HTTPException(
                    status_code=400,
                    detail="Only audio and video files are supported"
                )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(audio_file.filename)[1]) as temp_file:
            # Save uploaded file
            content = audio_file.file.read()
            temp_file.write(content)
            temp_file.flush()
            temp_file_path = temp_file.name
        
        try:
            # Process the audio file using content processor
            # Create a temporary URL for the file
            file_url = f"file://{temp_file_path}"
            
            # Use the content processor's audio processing method
            from ..services.enhanced_web_loader import EnhancedWebLoader
            from faster_whisper import WhisperModel
            from ..core.config import settings
            
            # Initialize Whisper model
            whisper_model = WhisperModel(
                model_size_or_path=settings.WHISPER_MODEL_SIZE,
                device=settings.WHISPER_DEVICE,
                compute_type=settings.WHISPER_COMPUTE_TYPE,
            )
            
            # Transcribe audio
            segments, info = whisper_model.transcribe(
                temp_file_path,
                beam_size=5,
                vad_filter=True,
                word_timestamps=False
            )
            
            # Extract text from segments
            texts = []
            for segment in segments:
                if hasattr(segment, 'text') and segment.text.strip():
                    texts.append(segment.text.strip())
            
            if not texts:
                raise HTTPException(
                    status_code=400,
                    detail="No speech detected in the audio file"
                )
            
            transcript = ' '.join(texts)
            
            # Create metadata
            metadata = {
                "source": "file_upload",
                "filename": audio_file.filename,
                "content_type": audio_file.content_type,
                "file_size": len(content),
                "content_length": len(transcript),
                "transcription_method": "whisper_local"
            }
            
            # Create content record
            db_content = Content(
                user_id=current_user.id,
                url=f"uploaded://{audio_file.filename}",  # Special URL format for uploads
                content_type="uploaded_audio",
                title=title or audio_file.filename,
                description=description or f"Uploaded audio file: {audio_file.filename}",
                transcript=transcript,
                content_metadata=metadata
            )
            
            db.add(db_content)
            db.commit()
            db.refresh(db_content)
            
            # Add to vector database
            vector_id = vector_service.add_content(
                content_id=db_content.id,
                text=transcript,
                metadata={
                    'user_id': current_user.id,
                    'content_type': 'uploaded_audio',
                    'title': title or audio_file.filename,
                    'filename': audio_file.filename,
                    'source': 'file_upload'
                }
            )
            
            # Update content with vector ID
            db_content.vector_id = vector_id
            db.commit()
            db.refresh(db_content)
            
            return db_content
            
        finally:
            # Clean up temporary file
            try:
                if os.path.exists(temp_file_path):
                    os.unlink(temp_file_path)
            except Exception:
                pass
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing audio file: {str(e)}"
        )


@router.get("/{content_id}/transcript")
def get_content_transcript(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Return transcript text only for a given content item"""
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.user_id == current_user.id
    ).first()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )
    return {"id": content.id, "title": content.title, "transcript": content.transcript or ""}


@router.post("/{content_id}/summary")
def generate_content_summary(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate and return a summarized transcript using the configured LLM"""
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.user_id == current_user.id
    ).first()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )
    if not content.transcript:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No transcript available to summarize"
        )
    try:
        summary = llm_service.generate_summary(content.transcript, content.content_type)
        return {"id": content.id, "title": content.title, "summary": summary}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )


@router.post("/ingest-url")
def ingest_youtube_url(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Run full pipeline for a YouTube URL and save content + embeddings."""
    try:
        url = payload.get("url")
        if not url:
            raise HTTPException(status_code=400, detail="url is required")

        # 1) Download audio
        audio_path, title = yt_ingest.download_audio(url)

        # 2) Transcribe
        transcript = yt_ingest.transcribe_audio(audio_path)

        # 3) Save content row
        db_content = Content(
            user_id=current_user.id,
            url=url,
            content_type='youtube',
            title=title,
            description=None,
            transcript=transcript,
            content_metadata={"timestamp": int(__import__('time').time())}
        )
        db.add(db_content)
        db.commit()
        db.refresh(db_content)

        # 4) Save embeddings to Qdrant
        vector_id = yt_ingest.save_transcript_to_qdrant(
            content_id=db_content.id,
            transcript=transcript,
            metadata={
                'user_id': current_user.id,
                'content_type': 'youtube',
                'title': title,
                'url': url,
            }
        )
        if vector_id:
            db_content.vector_id = vector_id
            db.commit()
            db.refresh(db_content)

        # 5) Summarize with Ollama
        summary = yt_ingest.summarize_with_ollama(transcript)

        return {
            "id": db_content.id,
            "url": url,
            "title": title,
            "summary": summary,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Ingestion failed: {str(e)}")


@router.get("/get-summary")
def get_summary_by_url(
    url: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Process YouTube URL and return summary. If content exists, use it; otherwise process on-the-fly."""
    # First check if content already exists
    content = db.query(Content).filter(
        Content.url == url,
        Content.user_id == current_user.id
    ).order_by(Content.created_at.desc()).first()
    
    if content and content.transcript:
        # Use existing content
        try:
            summary = llm_service.generate_summary(content.transcript, content.content_type)
            return {"url": url, "title": content.title, "summary": summary}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")
    
    # If no existing content, process URL on-the-fly
    try:
        # Use the URL classifier to process any supported URL type
        processed_data = url_classifier.process_url(url)
        
        # Create content record
        db_content = Content(
            user_id=current_user.id,
            url=url,
            content_type=processed_data['content_type'],
            title=processed_data.get('title'),
            description=processed_data.get('description'),
            transcript=processed_data.get('transcript'),
            content_metadata=processed_data.get('metadata')
        )
        
        db.add(db_content)
        db.commit()
        db.refresh(db_content)
        
        # Add to vector database
        if processed_data.get('transcript'):
            vector_id = vector_service.add_content(
                content_id=db_content.id,
                text=processed_data['transcript'],
                metadata={
                    'user_id': current_user.id,
                    'content_type': processed_data['content_type'],
                    'title': processed_data.get('title', ''),
                    'url': url
                }
            )
            
            # Update content with vector ID
            db_content.vector_id = vector_id
            db.commit()
            db.refresh(db_content)
        
        # Generate summary
        summary = llm_service.generate_summary(processed_data['transcript'], processed_data['content_type'])
        
        return {
            "url": url, 
            "title": processed_data.get('title', 'Untitled'), 
            "summary": summary
        }
        
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error processing URL: {str(e)}")


@router.get("/", response_model=List[ContentResponse])
def get_user_content(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all content for the current user"""
    content = db.query(Content).filter(Content.user_id == current_user.id).all()
    return content


@router.get("/{content_id}", response_model=ContentResponse)
def get_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific content by ID"""
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.user_id == current_user.id
    ).first()
    
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )
    
    return content


@router.delete("/{content_id}")
def delete_content(
    content_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete content and remove from vector database"""
    content = db.query(Content).filter(
        Content.id == content_id,
        Content.user_id == current_user.id
    ).first()
    
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Content not found"
        )
    
    # Remove from vector database (best-effort)
    try:
        vector_service.delete_content(content_id)
    except Exception as e:
        # Log but don't block deletion
        print(f"Vector delete failed for content_id={content_id}: {e}")
    
    # Delete from database
    db.delete(content)
    db.commit()
    
    return {"message": "Content deleted successfully"}


@router.post("/ask")
def ask_content(
    payload: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Ask questions about your content using Agentic RAG"""
    try:
        query = payload.get("query")
        content_ids = payload.get("content_ids")  # Optional: limit to specific content
        model = payload.get("model")  # Optional: specify model
        provider = payload.get("provider")  # Optional: specify provider
        stream_logs = payload.get("stream_logs", False)  # Optional: enable streaming logs
        session_id = payload.get("session_id")  # Optional: conversation session ID
        
        if not query:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Query is required"
            )
        
        # If content_ids specified, verify they belong to the user
        if content_ids:
            user_content_ids = [c.id for c in db.query(Content).filter(
                Content.user_id == current_user.id
            ).all()]
            
            # Filter to only user's content
            content_ids = [cid for cid in content_ids if cid in user_content_ids]
            
            if not content_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No valid content IDs found for your account"
                )
        
        # Process the query using agentic RAG
        result = agentic_rag_service.process_query(
            query=query,
            content_ids=content_ids,
            model=model,
            provider=provider,
            stream_logs=stream_logs,
            session_id=session_id
        )
        
        return {
            "query": query,
            "answer": result["answer"],
            "success": result["success"],
            "session_id": result.get("session_id"),
            "tools_used": result.get("tools_used", []),
            "message_history": result.get("message_history", []),
            "conversation_length": result.get("conversation_length", 0),
            "metadata": {
                "content_ids_searched": content_ids,
                "model": model,
                "provider": provider
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing query: {str(e)}"
        )
