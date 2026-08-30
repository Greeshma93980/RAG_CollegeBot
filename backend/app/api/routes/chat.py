import json
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.routes.auth import get_current_user
from app.db.database import get_db
from app.models.conversation import Conversation, Feedback, Message
from app.models.user import User
from app.schemas.chat import FeedbackRequest, QueryRequest, QueryResponse
from app.services.rag_service import perform_rag

router = APIRouter()


@router.post("/conversations")
async def create_conversation(payload: dict | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    title = (payload or {}).get("title") or "New conversation"
    convo = Conversation(id=str(uuid.uuid4()), user_id=current_user.id, title=title)
    db.add(convo)
    db.commit()
    db.refresh(convo)
    return {"id": convo.id, "title": convo.title, "created_at": convo.created_at.isoformat()}


@router.get("/conversations")
async def list_conversations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    convos = db.query(Conversation).filter(Conversation.user_id == current_user.id).order_by(Conversation.created_at.desc()).all()
    result = []
    for convo in convos:
        last_message = db.query(Message).filter(Message.conversation_id == convo.id).order_by(Message.created_at.desc()).first()
        result.append({
            "id": convo.id,
            "title": convo.title,
            "updated_at": convo.updated_at.isoformat() if convo.updated_at else convo.created_at.isoformat(),
            "last_message": last_message.content if last_message else "",
        })
    return {"conversations": result}


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    convo = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    msgs = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
    return {"conversation": {"id": convo.id, "title": convo.title}, "messages": [{
        "id": msg.id,
        "sender": msg.sender,
        "content": msg.content,
        "sources": json.loads(msg.sources) if msg.sources else [],
        "is_grounded": msg.is_grounded == "true",
        "created_at": msg.created_at.isoformat() if msg.created_at else None,
    } for msg in msgs]}


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    convo = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id).first()
    if not convo:
        raise HTTPException(status_code=404, detail="Conversation not found")
    db.query(Message).filter(Message.conversation_id == conversation_id).delete()
    db.delete(convo)
    db.commit()
    return {"message": "Conversation deleted"}


@router.post("/query", response_model=QueryResponse)
async def query(payload: QueryRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if not payload.question or not payload.question.strip():
        raise HTTPException(status_code=400, detail="A question is required")

    conversation_id = payload.conversation_id or str(uuid.uuid4())
    convo = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not convo:
        convo = Conversation(id=conversation_id, user_id=current_user.id, title=(payload.question[:30].strip() or "New conversation"))
        db.add(convo)
        db.commit()

    user_message = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        sender="user",
        content=payload.question,
        sources="[]",
        is_grounded="true",
    )
    db.add(user_message)
    db.commit()

    history_messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()).all()
    history_text = "\n".join(msg.content for msg in history_messages if msg.sender == "user")
    retrieval = perform_rag(payload.question, history_text, top_k=payload.top_k)
    answer = retrieval["answer"]
    sources = retrieval["sources"]
    is_grounded = retrieval["is_grounded"]

    assistant_message = Message(
        id=str(uuid.uuid4()),
        conversation_id=conversation_id,
        sender="assistant",
        content=answer,
        sources=json.dumps(sources),
        is_grounded="true" if is_grounded else "false",
    )
    db.add(assistant_message)
    db.commit()
    db.refresh(assistant_message)

    return QueryResponse(answer=answer, sources=sources, is_grounded=is_grounded, conversation_id=conversation_id, message_id=assistant_message.id)


@router.post("/feedback")
async def submit_feedback(payload: FeedbackRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    feedback = Feedback(
        id=str(uuid.uuid4()),
        message_id=payload.message_id,
        user_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment,
    )
    db.add(feedback)
    db.commit()
    return {"message": "Feedback submitted"}


@router.get("/suggested-questions")
async def suggested_questions():
    return {
        "questions": [
            "What is the hostel fee structure?",
            "What are the admission requirements?",
            "When is the exam fee due?",
            "What is the campus placement policy?"
        ]
    }
