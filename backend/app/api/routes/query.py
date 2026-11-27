import logging

from fastapi import APIRouter, HTTPException, Request

from app.schemas.query import QueryRequest, QueryResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/query", response_model=QueryResponse)
def query(payload: QueryRequest, request: Request) -> QueryResponse:
    retrieval = request.app.state.retrieval
    generation = request.app.state.generation

    chunks = retrieval.retrieve(payload.question)

    try:
        answer, sources = generation.generate(payload.question, chunks)
    except Exception:
        logger.exception("LLM generation failed")
        raise HTTPException(
            status_code=503,
            detail="Language model is unavailable. Make sure Ollama is running.",
        )

    return QueryResponse(answer=answer, sources=sources)
