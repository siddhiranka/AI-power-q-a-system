# 📄 AI-Powered Document Question Answering System (RAG)

A Retrieval-Augmented Generation (RAG) application that lets you upload one or
more documents (PDF, TXT, DOCX) and ask natural-language questions about their
contents. The system retrieves the most relevant passages from your documents
using semantic search and passes them to **Claude** to generate accurate,
grounded, source-cited answers.

## ✨ Features

- **Multi-format document upload**: PDF, TXT, and DOCX, multiple files at once
- **Smart chunking**: recursive text splitting with configurable size/overlap so
  context isn't lost at chunk boundaries
- **Semantic search**: local embeddings (`sentence-transformers`, all-MiniLM-L6-v2)
  + a FAISS vector index for fast, free, offline similarity search (no
  embedding API key needed)
- **RAG-based answer generation**: retrieved passages are injected into the
  prompt sent to Claude, so answers are grounded in your documents, not
  hallucinated
- **Source citations**: every answer shows which file/page the information
  came from, with a relevance score
- **Conversational memory**: follow-up questions retain chat context
- **Simple, clean Streamlit UI** — no frontend build step required

## 🏗️ Architecture

```
┌─────────────┐     ┌────────────────┐     ┌─────────────────┐
│   Upload     │────▶│  Document       │────▶│  Text Chunker    │
│  PDF/TXT/DOCX│     │  Loader         │     │  (overlap-aware) │
└─────────────┘     └────────────────┘     └────────┬────────┘
                                                       │
                                                       ▼
                                            ┌─────────────────────┐
                                            │  Embedding Model     │
                                            │ (sentence-transformers)│
                                            └──────────┬──────────┘
                                                       │
                                                       ▼
                                            ┌─────────────────────┐
                                            │  FAISS Vector Index  │
                                            └──────────┬──────────┘
                                                       │  top-k similarity search
                                                       ▼
┌─────────────┐     ┌────────────────┐     ┌─────────────────────┐
│  User asks   │────▶│  Retrieve      │────▶│  Claude (RAG prompt) │
│  a question  │     │  relevant chunks│     │  generates answer    │
└─────────────┘     └────────────────┘     └──────────┬──────────┘
                                                       │
                                                       ▼
                                          Answer + cited sources shown in UI
```

### Project structure

```
doc-qa-rag/
├── app.py                     # Streamlit UI — entry point
├── backend/
│   ├── document_loader.py     # PDF/TXT/DOCX parsing
│   ├── chunker.py              # Overlap-aware text chunking
│   ├── vector_store.py         # Embeddings + FAISS index
│   └── rag_engine.py           # Retrieval + Claude prompt/generation
├── sample_docs/
│   └── sample_policy.txt       # Sample document to try the app with
├── requirements.txt
├── .env.example
└── README.md
```

## 🚀 Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/doc-qa-rag.git
cd doc-qa-rag
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

> The first run will download the `all-MiniLM-L6-v2` embedding model
> (~90 MB) from Hugging Face automatically — this requires an internet
> connection once, after which it's cached locally.

### 4. Add your Anthropic API key

Get a key from [console.anthropic.com](https://console.anthropic.com/), then either:

**Option A** — create a `.env` file:
```bash
cp .env.example .env
# then edit .env and paste your key
```

**Option B** — paste it directly into the sidebar text field when the app is running.

### 5. Run the app

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`.

### 6. Try it out

1. Upload `sample_docs/sample_policy.txt` (or your own PDF/TXT/DOCX) in the sidebar
2. Click **Process Documents**
3. Ask a question in the chat box, e.g.:
   - *"How many days of maternity leave are employees entitled to?"*
   - *"Can I work fully remote?"*
   - *"What happens to unused leave at the end of the year?"*
4. Expand **📚 Sources used** under each answer to see which file/page it came from

## ⚙️ Configuration options (sidebar)

| Setting | Description | Default |
|---|---|---|
| Chunk size | Max characters per chunk | 800 |
| Chunk overlap | Characters repeated between consecutive chunks | 150 |
| Top-k | Number of chunks retrieved per question | 5 |

Larger documents or more technical content generally benefit from smaller
chunk sizes and higher top-k, at the cost of more tokens sent to the model.

## 🧠 How the RAG pipeline works

1. **Parsing** — `document_loader.py` extracts raw text per page (PDF) or as a
   whole (TXT/DOCX), keeping the source filename and page number attached to
   every piece of text.
2. **Chunking** — `chunker.py` splits long text into overlapping chunks,
   preferring to break on paragraph/sentence boundaries so meaning isn't cut
   mid-sentence.
3. **Embedding** — `vector_store.py` encodes each chunk into a 384-dimension
   vector using `all-MiniLM-L6-v2`, normalizes it, and stores it in a FAISS
   `IndexFlatIP` index (inner product on normalized vectors = cosine similarity).
4. **Retrieval** — when a question is asked, it's embedded the same way and
   the top-k most similar chunks are retrieved from FAISS.
5. **Generation** — `rag_engine.py` builds a prompt containing the retrieved
   chunks (with source/page labels) plus the question, and sends it to Claude
   with a system prompt instructing it to answer only from the given context
   and cite sources — minimizing hallucination.

## 🔧 Tech Stack

- **Frontend**: Streamlit
- **Document parsing**: pypdf, python-docx
- **Embeddings**: sentence-transformers (`all-MiniLM-L6-v2`, runs locally, free)
- **Vector database**: FAISS (Facebook AI Similarity Search)
- **LLM**: Claude (Anthropic API)

## 🎥 Demo Video

A demo video (`demo.mp4` / linked below) shows:
1. Uploading multiple documents (PDF + TXT)
2. Processing/indexing them
3. Asking several different questions and getting grounded, cited answers
4. A follow-up question that relies on chat context

> _Add your demo video link here after recording, e.g. a YouTube/Drive link._

## 📌 Notes & Limitations

- Scanned/image-only PDFs (no embedded text layer) won't extract text; add
  OCR (e.g. `pytesseract`) as an extension if needed.
- The in-memory FAISS index resets when the app restarts. For persistence
  across sessions, swap `IndexFlatIP` for `faiss.write_index`/`read_index`,
  or use a managed vector DB (Pinecone, Chroma, Weaviate, Qdrant).
- API usage costs apply based on your Anthropic plan/usage.

## 📄 License

MIT — feel free to use and adapt this project.
