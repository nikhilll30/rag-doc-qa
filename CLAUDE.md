# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

**Run the API (development):**
```bash
uvicorn app.main:app --reload
```

**Run the Streamlit UI (separate terminal):**
```bash
streamlit run ui/streamlit_app.py
```

**Run all tests:**
```bash
pytest tests/
```

**Run a single test file:**
```bash
pytest tests/test_chunking.py -v
```

**Run with Docker Compose:**
```bash
docker-compose up --build
```

**Required environment variable:** `ANTHROPIC_API_KEY` in a `.env` file at the project root.

## Architecture

Two independent entry points:

- **`app/main.py`** — FastAPI backend. Includes routers for document management (`/documents/*`) and querying (`/query`). All services are lazy-initialized on first use.

- **`ui/streamlit_app.py`** — Streamlit frontend. Talks to the API via `API_URL` env var (defaults to `http://localhost:8000`). Unlike the SQL Insight Agent project, this URL is configurable.

### Service layer (`app/services/`)

- **`document_processor.py`** — Ingestion pipeline: loads files via LangChain loaders, chunks with `RecursiveCharacterTextSplitter`, embeds with sentence-transformers, stores in ChromaDB with metadata (doc_id, filename, page_number, chunk_index).

- **`retriever.py`** — Hybrid search: runs both ChromaDB semantic search and BM25 keyword search, combines results via Reciprocal Rank Fusion (0.7 semantic / 0.3 keyword weighting). BM25 index is rebuilt per query from all stored chunks.

- **`qa_chain.py`** — Passes top-k retrieved chunks to Claude with a citation-enforcing prompt. Returns answer + structured source references.

- **`vector_store.py`** — ChromaDB wrapper. Uses cosine similarity, persists to `./chroma_db/`.

- **`embeddings.py`** — Lazy-loaded `all-MiniLM-L6-v2` model (384-dim vectors).

### Key design choice
The BM25 index in `retriever.py` is rebuilt on every query (not cached), because documents can be added/deleted at any time. For a small-to-medium document collection this is fast enough; at scale you'd want an incremental index.
