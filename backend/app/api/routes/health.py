from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def health_check():
    return {"status": "ok", "database": "sqlite", "vector_db": "chroma", "llm": "configured-or-fallback"}
