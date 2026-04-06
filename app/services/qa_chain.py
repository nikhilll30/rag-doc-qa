from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate

from app.config import settings
from app.services import retriever

QA_PROMPT = ChatPromptTemplate.from_template(
    """You are a document Q&A assistant. Answer the question based ONLY on the
provided context excerpts. For each claim in your answer, cite the source
using the format [Source: filename, Page X].

If the context does not contain enough information to answer the question,
explicitly state that the provided documents don't contain this information.

Context:
{context}

Chat History:
{chat_history}

Question: {question}"""
)

_llm = None


def get_llm() -> ChatAnthropic:
    global _llm
    if _llm is None:
        if not settings.anthropic_api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set. Add it to your .env file.")
        _llm = ChatAnthropic(
            model=settings.llm_model,
            anthropic_api_key=settings.anthropic_api_key,
            temperature=settings.llm_temperature,
        )
    return _llm


def format_context(results: dict) -> tuple[str, list[dict]]:
    """Format retrieved chunks into context string and source references."""
    context_parts = []
    sources = []

    documents = results["documents"][0] if results["documents"] else []
    metadatas = results["metadatas"][0] if results["metadatas"] else []

    for doc, metadata in zip(documents, metadatas):
        page = metadata.get("page_number", -1)
        page_display = page + 1 if page >= 0 else None
        filename = metadata.get("source_filename", "unknown")

        page_label = f"Page {page_display}" if page_display else "N/A"
        context_parts.append(
            f"[Source: {filename}, {page_label}]\n{doc}"
        )

        sources.append({
            "filename": filename,
            "page": page_display,
            "chunk_index": metadata.get("chunk_index", 0),
            "snippet": doc[:200] + "..." if len(doc) > 200 else doc,
        })

    return "\n\n---\n\n".join(context_parts), sources


def format_chat_history(chat_history: list[dict[str, str]]) -> str:
    if not chat_history:
        return "No previous conversation."
    lines = []
    for msg in chat_history[-5:]:  # Keep last 5 turns
        role = msg.get("role", "user")
        content = msg.get("content", "")
        lines.append(f"{role.capitalize()}: {content}")
    return "\n".join(lines)


def answer_question(question: str, chat_history: list[dict[str, str]] | None = None) -> dict:
    """Retrieve relevant chunks and generate an answer with citations."""
    if chat_history is None:
        chat_history = []

    # Hybrid search: semantic + BM25 with Reciprocal Rank Fusion
    results = retriever.hybrid_search(question, k=settings.max_retrieval_k)

    context_str, sources = format_context(results)

    if not context_str:
        return {
            "answer": "No documents have been uploaded yet. Please upload a document first.",
            "sources": [],
        }

    # Generate answer with Claude
    llm = get_llm()
    chain = QA_PROMPT | llm
    response = chain.invoke({
        "context": context_str,
        "chat_history": format_chat_history(chat_history),
        "question": question,
    })

    return {
        "answer": response.content,
        "sources": sources,
    }
