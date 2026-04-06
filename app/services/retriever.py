from rank_bm25 import BM25Okapi

from app.config import settings
from app.services import embeddings, vector_store


def _tokenize(text: str) -> list[str]:
    """Simple whitespace tokenization with lowercasing."""
    return text.lower().split()


def hybrid_search(query: str, k: int = settings.max_retrieval_k) -> dict:
    """
    Combine semantic search (ChromaDB) with keyword search (BM25)
    using Reciprocal Rank Fusion (RRF) to get the best of both.
    """
    # --- Semantic search ---
    query_embedding = embeddings.embed_query(query)
    semantic_results = vector_store.query_similar(query_embedding, k=k * 2)

    semantic_ids = semantic_results["ids"][0] if semantic_results["ids"] else []
    semantic_docs = semantic_results["documents"][0] if semantic_results["documents"] else []
    semantic_metas = semantic_results["metadatas"][0] if semantic_results["metadatas"] else []

    # --- BM25 keyword search ---
    all_chunks = vector_store.get_all_chunks()
    all_ids = all_chunks["ids"]
    all_docs = all_chunks["documents"]
    all_metas = all_chunks["metadatas"]

    if not all_docs:
        return {"documents": [[]], "metadatas": [[]], "ids": [[]]}

    tokenized_corpus = [_tokenize(doc) for doc in all_docs]
    bm25 = BM25Okapi(tokenized_corpus)
    bm25_scores = bm25.get_scores(_tokenize(query))

    # Get top BM25 results
    bm25_ranked = sorted(
        enumerate(bm25_scores), key=lambda x: x[1], reverse=True
    )[:k * 2]

    bm25_ids = [all_ids[idx] for idx, _ in bm25_ranked]

    # --- Reciprocal Rank Fusion ---
    rrf_constant = 60  # Standard RRF constant
    scores = {}

    # Score semantic results
    for rank, chunk_id in enumerate(semantic_ids):
        scores[chunk_id] = scores.get(chunk_id, 0) + (
            settings.semantic_weight / (rrf_constant + rank + 1)
        )

    # Score BM25 results
    for rank, chunk_id in enumerate(bm25_ids):
        scores[chunk_id] = scores.get(chunk_id, 0) + (
            settings.keyword_weight / (rrf_constant + rank + 1)
        )

    # Sort by fused score and take top k
    top_ids = sorted(scores, key=scores.get, reverse=True)[:k]

    # Build a lookup from all available data
    id_to_doc = {}
    id_to_meta = {}

    for i, chunk_id in enumerate(semantic_ids):
        id_to_doc[chunk_id] = semantic_docs[i]
        id_to_meta[chunk_id] = semantic_metas[i]

    for i, chunk_id in enumerate(all_ids):
        if chunk_id not in id_to_doc:
            id_to_doc[chunk_id] = all_docs[i]
            id_to_meta[chunk_id] = all_metas[i]

    # Assemble final results in ChromaDB return format
    final_docs = [id_to_doc[cid] for cid in top_ids if cid in id_to_doc]
    final_metas = [id_to_meta[cid] for cid in top_ids if cid in id_to_meta]
    final_ids = [cid for cid in top_ids if cid in id_to_doc]

    return {
        "documents": [final_docs],
        "metadatas": [final_metas],
        "ids": [final_ids],
    }
