from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.routes.auth import get_admin_user
from app.db.database import get_db
from app.models.conversation import Conversation, Feedback, Message
from app.models.document import Document
from app.models.user import User

router = APIRouter()


@router.get("/metrics")
async def metrics(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    total_documents = db.query(Document).count()
    processed_documents = db.query(Document).filter(Document.status == "PROCESSED").count()
    failed_documents = db.query(Document).filter(Document.status == "FAILED").count()
    total_students = db.query(User).filter(User.role == "student").count()
    total_conversations = db.query(Conversation).count()
    total_questions = db.query(Message).filter(Message.sender == "user").count()
    positive_feedback = db.query(Feedback).filter(Feedback.rating > 0).count()
    negative_feedback = db.query(Feedback).filter(Feedback.rating < 0).count()

    category_breakdown = (
        db.query(Document.category, func.count(Document.id).label("count"))
        .group_by(Document.category)
        .all()
    )

    return {
        "total_documents": total_documents,
        "processed_documents": processed_documents,
        "failed_documents": failed_documents,
        "total_students": total_students,
        "total_conversations": total_conversations,
        "total_questions": total_questions,
        "positive_feedback": positive_feedback,
        "negative_feedback": negative_feedback,
        "category_breakdown": [{"category": item[0], "count": item[1]} for item in category_breakdown],
    }


@router.get("/activity")
async def activity(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    recent_docs = db.query(Document).order_by(Document.created_at.desc()).limit(5).all()
    return {"recent_documents": [
        {"title": doc.title, "status": doc.status, "created_at": doc.created_at.isoformat()} for doc in recent_docs
    ]}


@router.get("/users")
async def users(db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    items = db.query(User).order_by(User.created_at.desc()).all()
    return {"users": [{"id": u.id, "email": u.email, "full_name": u.full_name, "role": u.role, "department": u.department} for u in items]}
