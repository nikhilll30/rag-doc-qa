import streamlit as st
import requests
import os

API_URL = os.getenv("API_URL", "http://localhost:8000")

st.set_page_config(
    page_title="RAG Document Q&A",
    page_icon="📄",
    layout="wide",
)

# --- Session state init ---
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Sidebar: Document Management ---
with st.sidebar:
    st.header("📁 Document Library")

    # Upload
    uploaded_file = st.file_uploader(
        "Upload a document",
        type=["pdf", "txt", "docx"],
        help="Supported formats: PDF, TXT, DOCX",
    )

    if uploaded_file and st.button("Process Document", type="primary", use_container_width=True):
        with st.spinner(f"Processing '{uploaded_file.name}'..."):
            try:
                files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
                response = requests.post(f"{API_URL}/documents/upload", files=files, timeout=120)
                if response.status_code == 200:
                    data = response.json()
                    st.success(f"✅ {data['message']}")
                else:
                    st.error(f"Error: {response.json().get('detail', 'Upload failed')}")
            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to the API. Is the backend running?")
            except Exception as e:
                st.error(f"Error: {e}")

    st.divider()

    # Document list
    st.subheader("Uploaded Documents")
    try:
        docs_response = requests.get(f"{API_URL}/documents/", timeout=10)
        if docs_response.status_code == 200:
            documents = docs_response.json()
            if not documents:
                st.info("No documents uploaded yet.")
            for doc in documents:
                with st.expander(f"📄 {doc['filename']}"):
                    st.caption(f"Chunks: {doc['num_chunks']}")
                    if doc.get("num_pages"):
                        st.caption(f"Pages: {doc['num_pages']}")

                    # Chunk insights
                    if st.button("View Chunks", key=f"chunks_{doc['doc_id']}"):
                        try:
                            chunks_resp = requests.get(
                                f"{API_URL}/documents/{doc['doc_id']}/chunks", timeout=10
                            )
                            if chunks_resp.status_code == 200:
                                chunks_data = chunks_resp.json()
                                for chunk in chunks_data["chunks"][:3]:
                                    st.text_area(
                                        f"Chunk {chunk['chunk_index']} (Page {chunk['page_number'] + 1}, {chunk['length']} chars)",
                                        chunk["text"],
                                        height=100,
                                        disabled=True,
                                        key=f"chunk_{doc['doc_id']}_{chunk['chunk_index']}",
                                    )
                                if len(chunks_data["chunks"]) > 3:
                                    st.caption(f"... and {len(chunks_data['chunks']) - 3} more chunks")
                        except Exception:
                            st.error("Could not load chunks")

                    # Delete button
                    if st.button("🗑️ Delete", key=f"del_{doc['doc_id']}"):
                        try:
                            del_resp = requests.delete(
                                f"{API_URL}/documents/{doc['doc_id']}", timeout=10
                            )
                            if del_resp.status_code == 200:
                                st.success("Deleted!")
                                st.rerun()
                            else:
                                st.error("Delete failed")
                        except Exception:
                            st.error("Could not delete document")
        else:
            st.warning("Could not fetch documents")
    except requests.exceptions.ConnectionError:
        st.warning("API not available")
    except Exception:
        st.warning("Could not load documents")

# --- Main area: Chat Interface ---
st.title("📄 RAG Document Q&A")
st.markdown("Upload documents and ask questions — powered by Claude AI and semantic search")
st.divider()

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            with st.expander("📚 Sources"):
                for src in message["sources"]:
                    page_info = f"Page {src['page']}" if src.get("page") else "N/A"
                    st.markdown(f"**{src['filename']}** — {page_info}")
                    st.caption(src["snippet"])

# Chat input
if prompt := st.chat_input("Ask a question about your documents..."):
    # Display user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Get answer
    with st.chat_message("assistant"):
        with st.spinner("Searching documents and generating answer..."):
            try:
                response = requests.post(
                    f"{API_URL}/query",
                    json={
                        "question": prompt,
                        "chat_history": st.session_state.chat_history,
                    },
                    timeout=120,
                )

                if response.status_code == 200:
                    data = response.json()
                    answer = data["answer"]
                    sources = data.get("sources", [])

                    st.markdown(answer)
                    if sources:
                        with st.expander("📚 Sources"):
                            for src in sources:
                                page_info = f"Page {src['page']}" if src.get("page") else "N/A"
                                st.markdown(f"**{src['filename']}** — {page_info}")
                                st.caption(src["snippet"])

                    st.caption(f"⏱ Answered in {data['time_taken_seconds']}s")

                    # Update history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                    })
                    st.session_state.chat_history.append({"role": "user", "content": prompt})
                    st.session_state.chat_history.append({"role": "assistant", "content": answer})

                else:
                    error_detail = response.json().get("detail", "Unknown error")
                    st.error(f"Error: {error_detail}")

            except requests.exceptions.ConnectionError:
                st.error("Cannot connect to the API. Is the backend running?")
            except Exception as e:
                st.error(f"Something went wrong: {e}")
