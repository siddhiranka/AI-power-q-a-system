"""
app.py
------
Streamlit front-end for the AI-powered Document Question Answering System.

Run with:  streamlit run app.py
"""

import os
import tempfile

import streamlit as st
from dotenv import load_dotenv

from backend.chunker import chunk_pages
from backend.document_loader import load_document
from backend.rag_engine import RAGEngine
from backend.vector_store import VectorStore

load_dotenv()

st.set_page_config(page_title="Document Q&A (RAG)", page_icon="📄", layout="wide")

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
if "vector_store" not in st.session_state:
    with st.spinner("Loading embedding model (first run only)..."):
        st.session_state.vector_store = VectorStore()

if "processed_files" not in st.session_state:
    st.session_state.processed_files = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []  # list of {"role", "content"} for display

if "claude_history" not in st.session_state:
    st.session_state.claude_history = []  # raw message history sent to the API

# ---------------------------------------------------------------------------
# Sidebar: API key + upload + processing
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Setup")

    api_key_input = st.text_input(
        "Anthropic API Key",
        type="password",
        value=os.environ.get("ANTHROPIC_API_KEY", ""),
        help="Get a key from https://console.anthropic.com/. "
        "You can also set ANTHROPIC_API_KEY in a .env file instead.",
    )

    st.divider()
    st.header("📁 Upload Documents")
    uploaded_files = st.file_uploader(
        "Upload one or more PDF, TXT, or DOCX files",
        type=["pdf", "txt", "docx"],
        accept_multiple_files=True,
    )

    chunk_size = st.slider("Chunk size (characters)", 300, 2000, 800, step=100)
    overlap = st.slider("Chunk overlap (characters)", 0, 400, 150, step=50)
    top_k = st.slider("Chunks retrieved per question (top-k)", 1, 10, 5)

    if st.button("🚀 Process Documents", type="primary", use_container_width=True):
        if not uploaded_files:
            st.warning("Please upload at least one document first.")
        else:
            new_files = [
                f for f in uploaded_files if f.name not in st.session_state.processed_files
            ]
            if not new_files:
                st.info("All uploaded files have already been processed.")
            else:
                progress = st.progress(0.0, text="Processing documents...")
                total_chunks = 0
                for i, uploaded_file in enumerate(new_files):
                    suffix = os.path.splitext(uploaded_file.name)[1]
                    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                        tmp.write(uploaded_file.read())
                        tmp_path = tmp.name

                    try:
                        pages = load_document(tmp_path)
                        # Restore the original filename for citation purposes
                        for p in pages:
                            p.source = uploaded_file.name
                        chunks = chunk_pages(pages, chunk_size=chunk_size, overlap=overlap)
                        st.session_state.vector_store.add_chunks(chunks)
                        total_chunks += len(chunks)
                        st.session_state.processed_files.append(uploaded_file.name)
                    except Exception as e:
                        st.error(f"Failed to process {uploaded_file.name}: {e}")
                    finally:
                        os.unlink(tmp_path)

                    progress.progress((i + 1) / len(new_files), text=f"Processed {uploaded_file.name}")

                progress.empty()
                st.success(f"Indexed {total_chunks} chunks from {len(new_files)} file(s).")

    if st.session_state.processed_files:
        st.divider()
        st.subheader("✅ Indexed Documents")
        for fname in st.session_state.processed_files:
            st.write(f"- {fname}")

        if st.button("🗑️ Clear all documents", use_container_width=True):
            st.session_state.vector_store.reset()
            st.session_state.processed_files = []
            st.session_state.chat_history = []
            st.session_state.claude_history = []
            st.rerun()

# ---------------------------------------------------------------------------
# Main panel: chat interface
# ---------------------------------------------------------------------------
st.title("📄 AI-Powered Document Question Answering")
st.caption(
    "Upload documents in the sidebar, then ask questions about their contents. "
    "Answers are generated with Retrieval-Augmented Generation (RAG): relevant "
    "passages are retrieved from your documents and passed to Claude to ground its answer."
)

for msg in st.session_state.chat_history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("📚 Sources used"):
                for s in msg["sources"]:
                    st.write(f"- **{s['file']}**, page {s['page']} (similarity: {s['score']})")

question = st.chat_input("Ask a question about your uploaded documents...")

if question:
    if not api_key_input:
        st.error("Please enter your Anthropic API key in the sidebar first.")
    elif st.session_state.vector_store.is_empty():
        st.error("Please upload and process at least one document first.")
    else:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Retrieving relevant passages and generating answer..."):
                engine = RAGEngine(st.session_state.vector_store, api_key=api_key_input)
                result = engine.answer(
                    question,
                    top_k=top_k,
                    chat_history=st.session_state.claude_history,
                )
                st.markdown(result["answer"])
                if result["sources"]:
                    with st.expander("📚 Sources used"):
                        for s in result["sources"]:
                            st.write(f"- **{s['file']}**, page {s['page']} (similarity: {s['score']})")

        st.session_state.chat_history.append(
            {"role": "assistant", "content": result["answer"], "sources": result["sources"]}
        )
        # keep raw API history in sync so follow-up questions have conversational context
        st.session_state.claude_history.append({"role": "user", "content": question})
        st.session_state.claude_history.append({"role": "assistant", "content": result["answer"]})
