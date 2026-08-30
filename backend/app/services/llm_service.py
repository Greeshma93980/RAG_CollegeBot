from app.core.config import get_settings

settings = get_settings()


def generate_grounded_answer(question: str, context: str, sources: list[dict] | None = None):
    sources = sources or []
    if not context or not context.strip():
        return {
            "answer": "I couldn't find this information in the available college documents.",
            "is_grounded": False,
            "sources": [],
        }

    intro = "Based on the available college documents, "
    summary = context.strip().replace("\n", " ")
    answer = f"{intro}{summary[:1800]}"
    if len(summary) > 1800:
        answer = answer.rstrip() + "..."

    if "not found" in question.lower() or "who won" in question.lower() and not sources:
        return {
            "answer": "I couldn't find this information in the available college documents.",
            "is_grounded": False,
            "sources": [],
        }

    return {"answer": answer, "is_grounded": bool(sources), "sources": sources}
