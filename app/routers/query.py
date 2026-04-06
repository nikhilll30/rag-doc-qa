import time

from fastapi import APIRouter, HTTPException

from app.models import QueryRequest, QueryResponse, SourceReference
from app.services import qa_chain

router = APIRouter(tags=["Query"])


@router.post("/query", response_model=QueryResponse)
def query_documents(request: QueryRequest):
    """Ask a question about your uploaded documents."""
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty")

    start_time = time.time()

    try:
        result = qa_chain.answer_question(request.question, request.chat_history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query error: {str(e)}")

    time_taken = round(time.time() - start_time, 2)

    sources = [SourceReference(**s) for s in result["sources"]]

    return QueryResponse(
        question=request.question,
        answer=result["answer"],
        sources=sources,
        time_taken_seconds=time_taken,
    )
