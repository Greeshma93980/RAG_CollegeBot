from app.core.config import get_settings
from app.services.document_processor import parse_documents_for_processing
from app.services.llm_service import generate_grounded_answer
from app.services.vector_store import vector_store

settings = get_settings()


def perform_rag(question: str, history_text: str = "", top_k: int | None = None):
    top_k = top_k or settings.rag_top_k
    results = vector_store.query(question, top_k=top_k)

    if not results:
        return {
            "answer": "I couldn't find this information in the available college documents.",
            "sources": [],
            "is_grounded": False,
        }

    strong_matches = [item for item in results if item["similarity_score"] >= settings.rag_relevance_threshold]
    context_parts = []
    sources = []

    for item in strong_matches:
        metadata = item.get("metadata") or {}
        content = item.get("content") or ""
        if not content:
            continue
        context_parts.append(content)
        sources.append({
            "document_id": metadata.get("document_id"),
            "document_name": metadata.get("document_name"),
            "page_number": metadata.get("page_number"),
            "category": metadata.get("category"),
            "department": metadata.get("department"),
            "similarity_score": round(float(item.get("similarity_score", 0)) * 100, 1),
            "excerpt": content[:240],
        })

    if not context_parts:
        return {
            "answer": "I couldn't find this information in the available college documents.",
            "sources": [],
            "is_grounded": False,
        }

    grounded = generate_grounded_answer(question, "\n".join(context_parts), sources)
    return {
        "answer": grounded["answer"],
        "sources": grounded["sources"],
        "is_grounded": grounded["is_grounded"],
    }
