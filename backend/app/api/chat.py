from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from ..core.database import get_db
from ..core.dependencies import get_current_user
from ..models.user import User
from ..models.content import ChatSession, ChatMessage
from ..schemas.content import (
    ChatSessionCreate, ChatSessionResponse, 
    ChatMessageCreate, ChatMessageResponse, ChatRequest
)
from ..services.vector_service import VectorService
from ..services.llm_service import LLMService
from ..services.agentic_rag_service import AgenticRAGService

router = APIRouter(prefix="/chat", tags=["chat"])

vector_service = VectorService()
llm_service = LLMService()
agentic_rag_service = AgenticRAGService()


@router.post("/session", response_model=ChatSessionResponse)
def create_chat_session(
    session_data: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new chat session"""
    # Verify that all content IDs belong to the user
    if session_data.content_ids:
        from ..models.content import Content
        user_content_ids = db.query(Content.id).filter(
            Content.user_id == current_user.id,
            Content.id.in_(session_data.content_ids)
        ).all()
        user_content_ids = [row[0] for row in user_content_ids]
        
        if len(user_content_ids) != len(session_data.content_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Some content IDs do not belong to the user"
            )
    
    # Create chat session
    db_session = ChatSession(
        user_id=current_user.id,
        title=session_data.title,
        content_ids=session_data.content_ids
    )
    
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    return db_session


@router.get("/sessions", response_model=List[ChatSessionResponse])
def get_chat_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all chat sessions for the current user"""
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).all()
    
    return sessions


@router.get("/session/{session_id}", response_model=ChatSessionResponse)
def get_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific chat session"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    return session


@router.get("/session/{session_id}/messages", response_model=List[ChatMessageResponse])
def get_chat_messages(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get messages for a chat session"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()
    
    return messages


@router.post("/message", response_model=ChatMessageResponse)
def send_message(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message and get AI response"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == chat_request.session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Save user message
    user_message = ChatMessage(
        session_id=chat_request.session_id,
        role="user",
        content=chat_request.message
    )
    db.add(user_message)
    db.commit()
    
    # Handle agent mode (RAG + web search) vs normal chat mode
    if chat_request.agent_mode:
        # Agent mode: First try RAG, then web search if no relevant content found
        context_chunks = vector_service.search_similar(
            query=chat_request.message,
            content_ids=session.content_ids or [],
            limit=5
        )
        
        # Check if RAG found relevant content (score threshold)
        has_relevant_rag_content = (
            context_chunks and 
            len(context_chunks) > 0 and 
            any(chunk.get('score', 0) > 0.3 for chunk in context_chunks)
        )
        
        if has_relevant_rag_content:
            # Use RAG content + web search for comprehensive answer
            rag_response = llm_service.chat_with_context(
                message=chat_request.message,
                context_chunks=context_chunks,
                model=chat_request.model,
                provider=chat_request.provider
            )
            
            # Also get web search for additional context
            search_result = llm_service.web_search_and_answer(
                query=chat_request.message,
                model=chat_request.model,
                provider=chat_request.provider,
                rag_context=rag_response  # Pass RAG context to web search
            )
            
            ai_response = search_result['answer']
        else:
            # No relevant RAG content, use web search only
            search_result = llm_service.web_search_and_answer(
                query=chat_request.message,
                model=chat_request.model,
                provider=chat_request.provider
            )
            
            ai_response = search_result['answer']
        
        # Format response with clickable sources
        if search_result.get('sources'):
            ai_response += "\n\n<strong>Web Sources:</strong><br/>\n"
            for i, source in enumerate(search_result['sources'], 1):
                ai_response += f"{i}. <a href=\"{source['url']}\" target=\"_blank\" rel=\"noopener noreferrer\">{source['title']}</a><br/>\n"
    else:
        # Normal chat mode - use content context only
        context_chunks = vector_service.search_similar(
            query=chat_request.message,
            content_ids=session.content_ids or [],
            limit=5
        )
        
        ai_response = llm_service.chat_with_context(
            message=chat_request.message,
            context_chunks=context_chunks,
            model=chat_request.model,
            provider=chat_request.provider
        )
    
    # Save AI response
    ai_message = ChatMessage(
        session_id=chat_request.session_id,
        role="assistant",
        content=ai_response
    )
    db.add(ai_message)
    db.commit()
    db.refresh(ai_message)
    
    return ai_message


@router.post("/agentic-message", response_model=ChatMessageResponse)
def send_agentic_message(
    chat_request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message using the agentic RAG system with streaming logs and conversation memory"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == chat_request.session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Save user message
    user_message = ChatMessage(
        session_id=chat_request.session_id,
        role="user",
        content=chat_request.message
    )
    db.add(user_message)
    db.commit()
    
    try:
        # Use agentic RAG service with streaming logs and session memory
        session_id = f"session_{chat_request.session_id}"
        
        result = agentic_rag_service.process_query(
            query=chat_request.message,
            content_ids=session.content_ids or [],
            model=chat_request.model,
            provider=chat_request.provider,
            stream_logs=True,  # Enable streaming logs
            session_id=session_id  # Use session-based memory
        )
        
        if result['success']:
            ai_response = result['answer']
            
            # Add metadata about tools used if available
            if result.get('tools_used'):
                ai_response += f"\n\n<small><em>Tools used: {', '.join(result['tools_used'])}</em></small>"
            
            # Add conversation length info
            if result.get('conversation_length', 0) > 2:
                ai_response += f"\n<small><em>(Conversation: {result['conversation_length']} messages)</em></small>"
        else:
            ai_response = result['answer']  # This will be the error message
        
    except Exception as e:
        ai_response = f"Error in agentic processing: {str(e)}"
    
    # Save AI response
    ai_message = ChatMessage(
        session_id=chat_request.session_id,
        role="assistant",
        content=ai_response
    )
    db.add(ai_message)
    db.commit()
    db.refresh(ai_message)
    
    return ai_message


@router.get("/agentic-memory/{session_id}")
def get_agentic_memory_status(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get memory status for agentic RAG conversations"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Get memory status from agentic service
    agentic_session_id = f"session_{session_id}"
    conversation_history = agentic_rag_service.memory.get_conversation(agentic_session_id)
    
    return {
        "session_id": session_id,
        "agentic_session_id": agentic_session_id,
        "memory_length": len(conversation_history),
        "conversation_preview": [
            {
                "role": msg.type if hasattr(msg, 'type') else type(msg).__name__,
                "content": msg.content[:100] + "..." if len(msg.content) > 100 else msg.content
            }
            for msg in conversation_history[-4:]  # Show last 4 messages
        ],
        "memory_stats": {
            "total_conversations": len(agentic_rag_service.memory.conversations),
            "max_turns": agentic_rag_service.memory.max_turns,
            "expire_minutes": agentic_rag_service.memory.expire_minutes
        }
    }


@router.post("/session/{session_id}/summary")
def generate_summary(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate summary for a chat session"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    if not session.content_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content in this session to summarize"
        )
    
    # Get content for summarization
    from ..models.content import Content
    content_list = db.query(Content).filter(
        Content.id.in_(session.content_ids),
        Content.user_id == current_user.id
    ).all()
    
    if not content_list:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No content found for summarization"
        )
    
    # Combine content for summarization
    combined_content = "\n\n".join([
        f"Title: {content.title}\nType: {content.content_type}\nContent: {content.transcript}"
        for content in content_list
    ])
    
    # Generate summary
    summary = llm_service.generate_summary(
        content=combined_content,
        content_type="mixed content",
        model=None
    )
    
    return {"summary": summary}


@router.delete("/session/{session_id}")
def delete_chat_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete a chat session and all its messages"""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    # Delete all messages in the session
    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    
    # Delete the session
    db.delete(session)
    db.commit()
    
    return {"message": "Chat session deleted successfully"}


# Learning Tools Endpoints

@router.post("/session/{session_id}/learning/flashcards")
def generate_flashcards(
    session_id: int,
    count: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate flashcards from session content"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    if not session.content_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content in this session for flashcard generation. Please add content to your session first by processing URLs or uploading files."
        )
    
    # Get relevant context from vector database
    context_chunks = vector_service.search_similar(
        query="key concepts important facts main ideas definitions",
        content_ids=session.content_ids,
        limit=15  # Balanced amount for good coverage without overwhelming LLM
    )
    
    if not context_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content available for flashcard generation"
        )
    
    # Generate flashcards - count is used as max limit, actual number may vary
    flashcards = llm_service.generate_flashcards(
        content_chunks=context_chunks,
        count=min(count, 15)  # Limit max to prevent overwhelming responses
    )
    
    # Ensure we always return some flashcards or a helpful message
    if not flashcards:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate flashcards from the provided content. Please try again or ensure the content contains sufficient information."
        )
    
    return {
        "flashcards": flashcards,
        "count": len(flashcards),
        "message": f"Generated {len(flashcards)} flashcard(s) from your content"
    }


@router.post("/session/{session_id}/learning/quiz")
def generate_quiz(
    session_id: int,
    question_count: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate quiz from session content"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    if not session.content_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content in this session for quiz generation. Please add content to your session first by processing URLs or uploading files."
        )
    
    # Get relevant context from vector database
    context_chunks = vector_service.search_similar(
        query="main topics key concepts important information facts",
        content_ids=session.content_ids,
        limit=15
    )
    
    if not context_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content available for quiz generation"
        )
    
    # Generate quiz
    quiz_data = llm_service.generate_quiz(
        content_chunks=context_chunks,
        question_count=question_count
    )
    
    return quiz_data


@router.post("/session/{session_id}/learning/mindmap")
def generate_mindmap(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate mind map from session content"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    if not session.content_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content in this session for mind map generation. Please add content to your session first by processing URLs or uploading files."
        )
    
    # Get relevant context from vector database
    context_chunks = vector_service.search_similar(
        query="main themes topics concepts structure organization",
        content_ids=session.content_ids,
        limit=25  # Get comprehensive coverage for mind map
    )
    
    if not context_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content available for mind map generation"
        )
    
    # Generate mind map
    mindmap_data = llm_service.generate_mindmap(
        content_chunks=context_chunks
    )
    
    return mindmap_data


@router.post("/session/{session_id}/learning/compare")
def generate_comparison(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate comparison report from session content"""
    # Verify session belongs to user
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id
    ).first()
    
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found"
        )
    
    if not session.content_ids or len(session.content_ids) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Need at least 2 content items for comparison"
        )
    
    # Get relevant context from vector database
    context_chunks = vector_service.search_similar(
        query="main points perspectives opinions arguments conclusions",
        content_ids=session.content_ids,
        limit=30  # Get good coverage across all content
    )
    
    if not context_chunks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No content available for comparison"
        )
    
    # Generate comparison
    comparison_data = llm_service.generate_comparison(
        content_chunks=context_chunks
    )
    
    return comparison_data





