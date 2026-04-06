from app.services.embeddings import embed_texts, embed_query


def test_embed_texts_returns_list():
    texts = ["Hello world", "This is a test"]
    result = embed_texts(texts)
    assert len(result) == 2
    assert len(result[0]) == 384  # all-MiniLM-L6-v2 dimension


def test_embed_query_returns_vector():
    result = embed_query("test query")
    assert isinstance(result, list)
    assert len(result) == 384


def test_similar_texts_have_close_embeddings():
    texts = ["The cat sat on the mat", "A cat was sitting on a mat", "Quantum physics is complex"]
    vecs = embed_texts(texts)

    # Compute cosine similarity manually
    def cosine_sim(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x ** 2 for x in a) ** 0.5
        norm_b = sum(x ** 2 for x in b) ** 0.5
        return dot / (norm_a * norm_b)

    sim_similar = cosine_sim(vecs[0], vecs[1])
    sim_different = cosine_sim(vecs[0], vecs[2])

    assert sim_similar > sim_different
