from fastapi import APIRouter, UploadFile, File, HTTPException

from app.models import UploadResponse, DocumentInfo, DeleteResponse
from app.services import document_processor, vector_store

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """Upload a PDF, TXT, or DOCX file to the document store."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    try:
        file_bytes = await file.read()
        result = document_processor.process_upload(file.filename, file_bytes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(e)}")

    return UploadResponse(
        doc_id=result["doc_id"],
        filename=result["filename"],
        num_chunks=result["num_chunks"],
        num_pages=result["num_pages"],
        message=f"Successfully processed '{result['filename']}' into {result['num_chunks']} chunks",
    )


@router.get("/", response_model=list[DocumentInfo])
def list_documents():
    """List all uploaded documents."""
    docs = vector_store.get_all_documents_info()
    return [DocumentInfo(**doc) for doc in docs]


@router.delete("/{doc_id}", response_model=DeleteResponse)
def delete_document(doc_id: str):
    """Delete a document and all its chunks from the store."""
    deleted_count = vector_store.delete_by_doc_id(doc_id)
    if deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")

    return DeleteResponse(
        doc_id=doc_id,
        message=f"Deleted {deleted_count} chunks",
    )


@router.get("/{doc_id}/chunks")
def get_document_chunks(doc_id: str):
    """Get chunk details for a specific document (for the insights panel)."""
    data = vector_store.get_all_by_doc_id(doc_id)
    if not data["ids"]:
        raise HTTPException(status_code=404, detail=f"Document '{doc_id}' not found")

    chunks = []
    for i, (doc, metadata) in enumerate(zip(data["documents"], data["metadatas"])):
        chunks.append({
            "chunk_index": metadata.get("chunk_index", i),
            "page_number": metadata.get("page_number", -1),
            "text": doc,
            "length": len(doc),
        })

    return {
        "doc_id": doc_id,
        "filename": data["metadatas"][0]["source_filename"],
        "total_chunks": len(chunks),
        "chunks": sorted(chunks, key=lambda c: c["chunk_index"]),
    }
