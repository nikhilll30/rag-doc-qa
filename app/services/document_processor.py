import os
import uuid
import tempfile

from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader, TextLoader, Docx2txtLoader

from app.config import settings
from app.services import embeddings, vector_store


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx"}


def process_upload(filename: str, file_bytes: bytes) -> dict:
    """Process an uploaded file: load, chunk, embed, store. Returns summary."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}. Supported: {SUPPORTED_EXTENSIONS}")

    # Write to temp file for loaders that need a file path
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        # Load document
        if ext == ".pdf":
            loader = PyPDFLoader(tmp_path)
        elif ext == ".docx":
            loader = Docx2txtLoader(tmp_path)
        else:
            loader = TextLoader(tmp_path, encoding="utf-8")

        pages = loader.load()

        # Chunk
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
        )
        chunks = splitter.split_documents(pages)

        # Determine page count
        num_pages = len(pages) if ext == ".pdf" else None

        # Prepare data for vector store
        doc_id = str(uuid.uuid4())
        chunk_ids = []
        chunk_texts = []
        chunk_metadatas = []

        for i, chunk in enumerate(chunks):
            chunk_ids.append(f"{doc_id}_{i}")
            chunk_texts.append(chunk.page_content)
            chunk_metadatas.append({
                "doc_id": doc_id,
                "source_filename": filename,
                "page_number": chunk.metadata.get("page", -1),
                "chunk_index": i,
                "total_chunks": len(chunks),
                "total_pages": num_pages if num_pages else -1,
            })

        # Embed and store
        chunk_embeddings = embeddings.embed_texts(chunk_texts)
        vector_store.add_chunks(chunk_ids, chunk_texts, chunk_embeddings, chunk_metadatas)

        return {
            "doc_id": doc_id,
            "filename": filename,
            "num_chunks": len(chunks),
            "num_pages": num_pages,
        }

    finally:
        os.unlink(tmp_path)
