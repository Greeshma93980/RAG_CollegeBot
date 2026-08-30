import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.api.routes.auth import get_admin_user
from app.db.database import get_db
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.schemas.documents import DocumentMetadataUpdate, DocumentResponse
from app.services.document_processor import parse_documents_for_processing
from app.services.vector_store import vector_store

router = APIRouter()
UPLOAD_DIR = Path(__file__).resolve().parents[3] / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
ALLOWED_TYPES = {"pdf", "txt", "md", "docx"}
MAX_FILE_SIZE = 20 * 1024 * 1024


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = Form("General"),
    department: str = Form("All"),
    title: str | None = Form(None),
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="File is required")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File exceeds maximum size limit")

    doc_id = str(uuid.uuid4())
    target_file = UPLOAD_DIR / f"{doc_id}_{file.filename}"
    with open(target_file, "wb") as f:
        f.write(content)

    doc = Document(
        id=doc_id,
        title=title or file.filename,
        filename=file.filename,
        file_path=str(target_file),
        file_size=len(content),
        file_type=ext,
        category=category,
        department=department,
        status="UPLOADED",
        chunk_count=0,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"message": "Document uploaded successfully", "document": doc.id}


@router.get("/")
async def list_documents(
    db: Session = Depends(get_db),
    q: str | None = Query(None),
    status: str | None = Query(None),
    department: str | None = Query(None),
    category: str | None = Query(None),
    admin_user: User = Depends(get_admin_user),
):
    query = db.query(Document)
    if q:
        query = query.filter(Document.title.ilike(f"%{q}%"))
    if status:
        query = query.filter(Document.status == status)
    if department:
        query = query.filter(Document.department == department)
    if category:
        query = query.filter(Document.category == category)
    docs = query.order_by(Document.created_at.desc()).all()
    return {"documents": [
        {
            "id": doc.id,
            "title": doc.title,
            "filename": doc.filename,
            "file_size": doc.file_size,
            "file_type": doc.file_type,
            "category": doc.category,
            "department": doc.department,
            "status": doc.status,
            "chunk_count": doc.chunk_count,
            "error_message": doc.error_message,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
        }
        for doc in docs
    ]}


@router.get("/{document_id}")
async def get_document(document_id: str, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return {
        "id": doc.id,
        "title": doc.title,
        "filename": doc.filename,
        "file_size": doc.file_size,
        "file_type": doc.file_type,
        "category": doc.category,
        "department": doc.department,
        "status": doc.status,
        "chunk_count": doc.chunk_count,
        "error_message": doc.error_message,
        "created_at": doc.created_at.isoformat() if doc.created_at else None,
    }


@router.post("/{document_id}/process")
async def process_document(document_id: str, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status = "PROCESSING"
    db.commit()

    try:
        chunks = parse_documents_for_processing(doc.file_path, doc.file_type)
        if not chunks:
            raise ValueError("Document extraction produced no readable text")

        chunk_rows = []
        for idx, chunk in enumerate(chunks):
            chunk_id = f"{doc.id}-{idx}"
            chunk_rows.append({
                "id": chunk_id,
                "document_id": doc.id,
                "chunk_index": idx,
                "page_number": chunk.get("page_number"),
                "content": chunk["content"],
                "chunk_metadata": {
                    "title": doc.title,
                    "category": doc.category,
                    "department": doc.department,
                    "page": chunk.get("page_number"),
                    "doc_id": doc.id,
                },
                "vector_id": chunk_id,
            })

        for row in chunk_rows:
            existing = db.query(DocumentChunk).filter(DocumentChunk.id == row["id"]).first()
            if existing:
                db.delete(existing)
            db.add(DocumentChunk(**row))

        vector_store.upsert_chunks(doc.id, doc.filename, doc.category, doc.department, [
            {"content": item["content"], "page_number": item["page_number"]} for item in chunks
        ])

        doc.chunk_count = len(chunks)
        doc.status = "PROCESSED"
        doc.error_message = None
        db.commit()
        return {"message": "Document processed successfully", "chunks": len(chunks)}
    except Exception as exc:
        doc.status = "FAILED"
        doc.error_message = str(exc)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Document processing failed: {exc}") from exc


@router.post("/{document_id}/reprocess")
async def reprocess_document(document_id: str, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    vector_store.delete_document(doc.id)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
    return await process_document(document_id, db=db, admin_user=admin_user)


@router.patch("/{document_id}/metadata")
async def update_document_metadata(
    document_id: str,
    updates: DocumentMetadataUpdate,
    db: Session = Depends(get_db),
    admin_user: User = Depends(get_admin_user),
):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if updates.title is not None:
        doc.title = updates.title
    if updates.category is not None:
        doc.category = updates.category
    if updates.department is not None:
        doc.department = updates.department
    db.commit()
    return {"message": "Document metadata updated"}


@router.delete("/{document_id}")
async def delete_document(document_id: str, db: Session = Depends(get_db), admin_user: User = Depends(get_admin_user)):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    vector_store.delete_document(doc.id)
    db.query(DocumentChunk).filter(DocumentChunk.document_id == doc.id).delete()
    if os.path.exists(doc.file_path):
        os.remove(doc.file_path)
    db.delete(doc)
    db.commit()
    return {"message": "Document deleted successfully"}
