from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import documents, query

app = FastAPI(
    title="RAG Document Q&A",
    description="Upload documents and ask questions — powered by Claude AI and semantic search",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router)
app.include_router(query.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "RAG Document Q&A is running"}


@app.get("/")
def root():
    return {
        "message": "Welcome to RAG Document Q&A",
        "docs": "Visit /docs to try the API interactively",
        "endpoints": {
            "health": "GET /health",
            "upload": "POST /documents/upload",
            "list_docs": "GET /documents/",
            "delete_doc": "DELETE /documents/{doc_id}",
            "query": "POST /query",
        },
    }
