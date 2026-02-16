"""
chat.py
-------
FastAPI router for the AI coaching chat endpoints.
Integrates with Claude via claude_service and persists
conversation history in PostgreSQL.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.schema import ChatSession, ChatMessage, User
from app.services.claude_service import get_coaching_response

router = APIRouter(prefix="/chat", tags=["chat"])


# ---------- Request / Response Models ----------

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[int] = None  # None = start new session


class ChatResponse(BaseModel):
    response: str
    session_id: int


# ---------- Endpoints ----------

@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Send a message to the AI finance coach.

    - If session_id is provided, continues an existing conversation.
    - If not, creates a new session.
    - Conversation history is passed to Claude for multi-turn context.
    """
    # Get or create chat session
    if request.session_id:
        session = db.query(ChatSession).filter(
            ChatSession.id == request.session_id,
            ChatSession.user_id == current_user.id,
        ).first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chat session not found.",
            )
    else:
        session = ChatSession(user_id=current_user.id)
        db.add(session)
        db.commit()
        db.refresh(session)

    # Build conversation history for Claude (last 10 messages for context window efficiency)
    prior_messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session.id)
        .order_by(ChatMessage.created_at.asc())
        .limit(10)
        .all()
    )
    history = [{"role": msg.role, "content": msg.content} for msg in prior_messages]

    # Get Claude's response
    ai_response = get_coaching_response(
        user_message=request.message,
        user_id=current_user.id,
        conversation_history=history,
    )

    # Persist user message and AI response
    db.add(ChatMessage(session_id=session.id, role="user", content=request.message))
    db.add(ChatMessage(session_id=session.id, role="assistant", content=ai_response))
    db.commit()

    return ChatResponse(response=ai_response, session_id=session.id)


@router.get("/sessions")
def get_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all chat sessions for the current user."""
    sessions = (
        db.query(ChatSession)
        .filter(ChatSession.user_id == current_user.id)
        .order_by(ChatSession.started_at.desc())
        .all()
    )
    return sessions


@router.get("/sessions/{session_id}/messages")
def get_messages(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all messages in a specific chat session."""
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()

    if not session:
        raise HTTPException(status_code=404, detail="Session not found.")

    messages = (
        db.query(ChatMessage)
        .filter(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )
    return messages
