from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timezone
import uuid, json

from app.core.deps import get_db, get_current_user
from app.models.user import User, ChatSession, Message, Document, MessageRole
from app.schemas.schemas import (
    ChatSessionCreate, ChatSessionOut, ChatSessionUpdate, MessageOut, AskRequest
)
from app.services.vectors import search_similar
from app.services.llm_service import stream_answer

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/sessions", response_model=ChatSessionOut, status_code=201)
def create_session(
    body: ChatSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    docs = db.query(Document).filter(
        Document.id.in_(body.document_ids),
        Document.owner_id == current_user.id,
        Document.status == "ready",
    ).all()

    if not docs:
        raise HTTPException(status_code=400, detail="No valid ready documents found")

    session = ChatSession(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        title=body.title or f"Chat about {docs[0].original_name}",
    )
    session.documents = docs
    db.add(session)
    db.commit()
    db.refresh(session)

    result = ChatSessionOut(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        document_ids=[d.id for d in session.documents],
    )
    return result


@router.get("/sessions", response_model=List[ChatSessionOut])
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = db.query(ChatSession).filter(
        ChatSession.owner_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).all()

    return [
        ChatSessionOut(
            id=s.id,
            title=s.title,
            created_at=s.created_at,
            updated_at=s.updated_at,
            document_ids=[d.id for d in s.documents],
        )
        for s in sessions
    ]


@router.get("/sessions/{session_id}/messages", response_model=List[MessageOut])
def get_messages(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return session.messages


@router.post("/sessions/{session_id}/ask")
async def ask(
    session_id: str,
    body: AskRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    doc_ids = [d.id for d in session.documents]
    context_chunks = search_similar(body.question, doc_ids, top_k=5)

    # Save user message
    user_msg = Message(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role=MessageRole.user,
        content=body.question,
        sources=[],
    )
    db.add(user_msg)
    db.commit()

    history = [
        {"role": m.role.value, "content": m.content}
        for m in session.messages[:-1]  # exclude the one just added
    ]

    sources = [
        {"chunk_id": c["chunk_id"], "document_id": c["document_id"], "excerpt": c["text"][:200]}
        for c in context_chunks
    ]

    collected = []

    async def generate():
        async for token in stream_answer(body.question, context_chunks, history):
            collected.append(token)
            yield f"data: {json.dumps({'token': token})}\n\n"

        full_answer = "".join(collected)

        # Save assistant message
        assistant_msg = Message(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=MessageRole.assistant,
            content=full_answer,
            sources=sources,
        )
        db.add(assistant_msg)
        session.updated_at = datetime.now(timezone.utc)
        db.commit()

        yield f"data: {json.dumps({'done': True, 'sources': sources})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@router.patch("/sessions/{session_id}", response_model=ChatSessionOut)
def update_session(
    session_id: str,
    body: ChatSessionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    session.title = body.title
    session.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(session)
    return ChatSessionOut(
        id=session.id,
        title=session.title,
        created_at=session.created_at,
        updated_at=session.updated_at,
        document_ids=[d.id for d in session.documents],
    )


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.owner_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(session)
    db.commit()