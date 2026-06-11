# Local RAG Backend

A fully local Retrieval-Augmented Generation (RAG) backend built with **Flask**,
**Ollama** (Qwen for generation, `nomic-embed-text` for embeddings),
**ChromaDB** for vector search, **SQLite + SQLAlchemy** for metadata, and
**PyMuPDF** for PDF parsing.

It lets you upload PDFs, ask grounded questions with citations, and — when the
knowledge base cannot answer — records the question so an admin can review it
and upload the missing document.

---

## Features

- Upload PDFs, extract text **page by page**, chunk, embed, and index in ChromaDB.
- Grounded question answering: the model answers **only** from retrieved context.
- Returns **citations** (document name, page, chunk id) with every answer.
- Says *"I could not find this information in the uploaded documents."* when the
  knowledge base is insufficient — and never invents answers.
- Configurable **similarity threshold** decides whether retrieved context is
  strong enough.
- **Unanswered questions** are saved to SQLite (`pending`) for admin review.
- Admin can list/inspect unanswered questions, **ignore** them, or **resolve**
  them after uploading a missing document.
- Flask blueprints, CORS, logging, error handling, file validation, duplicate
  protection, clean JSON responses.

---

## Project structure

```
rag-backend/
├── app.py                  # App factory + entry point + error handlers
├── config.py               # Env-driven configuration
├── requirements.txt
├── database.py             # SQLAlchemy handle
├── models.py               # Document + UnansweredQuestion models
├── .env.example
├── services/
│   ├── pdf_loader.py       # PyMuPDF page-by-page extraction
│   ├── chunker.py          # Overlapping character chunking
│   ├── embeddings.py       # Ollama /api/embeddings
│   ├── vector_store.py     # ChromaDB wrapper (cosine)
│   ├── rag_service.py      # Ingestion + grounded answering
│   └── unanswered_service.py
├── routes/
│   ├── document_routes.py  # /api/documents/*
│   ├── chat_routes.py      # /api/chat
│   └── admin_routes.py     # /api/admin/*
├── uploads/                # Saved PDFs
├── chroma_db/              # Persistent Chroma index
└── app.db                  # SQLite (created on first run)
```

---

## 1. Installation

```bash
# From the project directory (BE/)
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

pip install --upgrade pip
pip install -r requirements.txt

# Optional: copy and edit environment variables
cp .env.example .env
```

### Install & start Ollama

Install Ollama from <https://ollama.com/download>, then make sure the server is
running (it usually starts automatically; otherwise run `ollama serve`).

---

## 2. Pull the Ollama models

```bash
# Answer-generation model (Qwen)
ollama pull qwen3:8b

# Embedding model
ollama pull nomic-embed-text
```

Verify they're available:

```bash
ollama list
```

> Want a smaller/faster LLM? Pull e.g. `qwen3:4b` and set `LLM_MODEL=qwen3:4b`
> in `.env`.

---

## 3. Run the Flask app

```bash
# Option A
python app.py

# Option B
flask --app app run --debug --port 5000
```

The API is now at `http://localhost:5000`. Visit `/` for a list of endpoints or
`/health` for a health check.

---

## 4. Test with curl

> All commands assume the server is at `http://localhost:5000`.

### Upload a PDF

```bash
curl -X POST http://localhost:5000/api/documents/upload \
  -F "file=@/path/to/employee_handbook.pdf"
```

Response:

```json
{
  "message": "Document uploaded and indexed successfully.",
  "document_name": "employee_handbook.pdf",
  "total_pages": 24,
  "total_chunks": 87
}
```

### List indexed documents

```bash
curl http://localhost:5000/api/documents
```

### Delete a document (and its chunks)

```bash
curl -X DELETE http://localhost:5000/api/documents/employee_handbook.pdf
```

### Ask a question

```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the leave policy?"}'
```

Answer found:

```json
{
  "answer": "Employees are entitled to 21 days of annual leave...",
  "citations": [
    { "document": "employee_handbook.pdf", "page": 12, "chunk_id": "employee_handbook.pdf::34" }
  ],
  "found_in_knowledge_base": true
}
```

Answer **not** found (also recorded for admin review):

```json
{
  "answer": "I could not find this information in the uploaded documents.",
  "citations": [],
  "found_in_knowledge_base": false,
  "unanswered_question_id": 5
}
```

### Admin: list unanswered questions

```bash
# All
curl http://localhost:5000/api/admin/unanswered-questions

# Filter by status (pending | resolved | ignored)
curl "http://localhost:5000/api/admin/unanswered-questions?status=pending"
```

### Admin: view one unanswered question

```bash
curl http://localhost:5000/api/admin/unanswered-questions/5
```

### Admin: ignore a question

```bash
curl -X PATCH http://localhost:5000/api/admin/unanswered-questions/5/ignore
```

### Admin: resolve a question

```bash
curl -X PATCH http://localhost:5000/api/admin/unanswered-questions/5/resolve \
  -H "Content-Type: application/json" \
  -d '{"resolved_by_document_name": "new_policy_document.pdf"}'
```

---

## 5. How grounded answering works

1. The question is embedded with `nomic-embed-text`.
2. The top `TOP_K` chunks are retrieved from ChromaDB (cosine similarity).
3. Chunks below `SIMILARITY_THRESHOLD` are discarded.
4. If nothing remains, the question is recorded as **unanswered** and the fixed
   not-found message is returned — the model is never called.
5. Otherwise, retrieved chunks are placed in a strict system prompt that forbids
   outside knowledge. If the model itself can't answer from the context, it
   returns the not-found message, which is also treated as unanswered.
6. On success, citations are built from the chunks that grounded the answer.

Tune behaviour via `.env`:

| Variable               | Default | Effect                                              |
|------------------------|---------|-----------------------------------------------------|
| `SIMILARITY_THRESHOLD` | `0.45`  | Higher = stricter (more "not found", less risk).    |
| `TOP_K`                | `5`     | Number of chunks retrieved per question.            |
| `CHUNK_SIZE`           | `1000`  | Characters per chunk.                               |
| `CHUNK_OVERLAP`        | `150`   | Overlap between adjacent chunks.                    |

---

## 6. Example admin workflow

1. **User asks a question** the documents don't cover:
   `POST /api/chat {"question": "What is the remote work allowance?"}`
2. **System cannot answer** → returns the not-found message with an
   `unanswered_question_id`.
3. **Question is saved as `pending`** in `unanswered_questions`.
4. **Admin reviews pending questions**:
   `GET /api/admin/unanswered-questions?status=pending`
5. **Admin uploads the missing document**:
   `POST /api/documents/upload -F "file=@remote_work_policy.pdf"`
6. **Admin marks the question resolved**:
   `PATCH /api/admin/unanswered-questions/<id>/resolve`
   `{"resolved_by_document_name": "remote_work_policy.pdf"}`

The next time the question is asked, the new document is in the knowledge base
and the system can answer it with citations.

---

## 7. Troubleshooting

**`Could not reach Ollama embeddings/chat endpoint`**
- Make sure Ollama is running: `ollama serve` (or check the desktop app).
- Confirm the URL: default `http://localhost:11434`. Override with
  `OLLAMA_BASE_URL`.

**`Ollama returned an empty embedding` / model not found**
- Pull the models: `ollama pull nomic-embed-text` and `ollama pull qwen3:8b`.
- Check names match `EMBEDDING_MODEL` / `LLM_MODEL` and `ollama list`.

**Everything comes back as "not found"**
- Your `SIMILARITY_THRESHOLD` may be too high — lower it (e.g. `0.35`).
- The PDF may be a scanned image (no extractable text). Such files raise a
  `422` on upload; they need OCR before ingestion.

**Answers are slow**
- On CPU, generation can take many seconds. Use a smaller model
  (`qwen3:4b`) or raise `OLLAMA_TIMEOUT`.

**Chroma / dimension mismatch errors after switching embedding models**
- Embeddings from different models have different sizes. If you change
  `EMBEDDING_MODEL`, delete the `chroma_db/` directory and re-ingest.

**Duplicate upload returns `409`**
- A document with the same filename is already indexed. Delete it first, or
  rename the file.

---

## Notes

- `app.db`, `chroma_db/`, and `uploads/` are created automatically on first run
  and are git-ignored.
- CORS is enabled for all origins to ease frontend development; restrict it for
  production.
