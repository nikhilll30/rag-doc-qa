import chromadb

from app.config import settings

_client = None
_collection = None


def get_collection() -> chromadb.Collection:
    global _client, _collection
    if _collection is None:
        _client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        _collection = _client.get_or_create_collection(
            name=settings.chroma_collection_name,
            metadata={"hnsw:space": "cosine"},
        )
    return _collection


def add_chunks(
    ids: list[str],
    documents: list[str],
    embeddings: list[list[float]],
    metadatas: list[dict],
) -> None:
    collection = get_collection()
    collection.add(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
    )


def query_similar(
    query_embedding: list[float], k: int = settings.max_retrieval_k
) -> dict:
    collection = get_collection()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=k,
        include=["documents", "metadatas", "distances"],
    )
    return results


def delete_by_doc_id(doc_id: str) -> int:
    collection = get_collection()
    existing = collection.get(where={"doc_id": doc_id})
    count = len(existing["ids"])
    if count > 0:
        collection.delete(ids=existing["ids"])
    return count


def get_all_by_doc_id(doc_id: str) -> dict:
    collection = get_collection()
    return collection.get(where={"doc_id": doc_id}, include=["documents", "metadatas"])


def get_all_documents_info() -> list[dict]:
    """Get summary info for all unique documents in the store."""
    collection = get_collection()
    all_data = collection.get(include=["metadatas"])

    docs = {}
    for metadata in all_data["metadatas"]:
        doc_id = metadata["doc_id"]
        if doc_id not in docs:
            docs[doc_id] = {
                "doc_id": doc_id,
                "filename": metadata["source_filename"],
                "num_chunks": 0,
                "num_pages": metadata.get("total_pages") if metadata.get("total_pages", -1) != -1 else None,
            }
        docs[doc_id]["num_chunks"] += 1

    return list(docs.values())


def get_all_chunks() -> dict:
    """Get all chunks with documents and metadata (for BM25 index)."""
    collection = get_collection()
    return collection.get(include=["documents", "metadatas"])
