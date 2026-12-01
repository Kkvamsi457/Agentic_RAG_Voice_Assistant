# Atlas Agentic RAG backend optimization patch

## Files included
- `backend/app/config.py`
- `backend/app/ingestion.py`
- `backend/servers/rag_mcp_server.py`
- `backend/app/main.py`
- `backend/.env.example`

## What changes
1. Uses the configured `sentence-transformers/all-MiniLM-L6-v2` model.
2. Loads the embedding model once per long-running process.
3. Embeds document chunks in batches and writes vectors to the persistent MongoDB Atlas Vector Search collection.
4. Persists original PDF binaries in MongoDB GridFS (`document_files` bucket).
5. Persists document metadata in MongoDB `documents`.
6. Persists extracted page text in `document_pages`.
7. Persists chunk text and citation metadata in `document_chunks`.
8. Uses SHA-256 file hashes to skip unchanged documents.
9. Reindexes only changed/forced documents; it no longer deletes the entire MongoDB Atlas Vector Search collection.
10. Adds `/api/documents/status` for ingestion status and metadata.
11. Warms the RAG MCP embedding model before accepting MCP requests, reducing first-query model-load latency.

## Existing configuration retained
- `EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2`
- `CHUNK_SIZE=1000`
- `CHUNK_OVERLAP=200`
- `TOP_K=5`
- `MAX_TOOL_STEPS=3`

Important: the current `split_text()` implementation interprets CHUNK_SIZE and CHUNK_OVERLAP as **word counts**, not tokens or characters. This patch deliberately preserves that behavior.

## MongoDB collections
- `documents`: one metadata record per PDF, including SHA-256, status, page/chunk counts and GridFS file reference.
- `document_pages`: extracted page text.
- `document_chunks`: chunk text, page number, chunk index, source and model metadata.
- `document_files.files` / `document_files.chunks`: original PDF bytes using GridFS.

## MongoDB Atlas Vector Search
Uses the existing persistent path and collection:
- Vector storage: MongoDB Atlas `document_chunks.embedding` (MongoDB Atlas Vector Search removed)
- `VECTOR_INDEX_NAME=document_chunks_vector_index`

The supplied backend archive already contains a `technical_documents` Chroma collection with 384-dimensional vectors, consistent with `all-MiniLM-L6-v2`. The ingestion code migrates each local PDF's legacy vectors in place by removing that PDF's previous vectors and writing the new metadata-rich vectors. It does not wipe the whole collection.

## Apply
1. Stop the backend.
2. Make a backup of `backend/chroma_db` and your MongoDB database.
3. Extract this patch into the project root and allow it to replace the five listed files.
4. Keep your existing `.env`; do not replace it with `.env.example`. Add optional batch variables only if desired:
   - `EMBEDDING_BATCH_SIZE=32`
   - `VECTOR_UPSERT_BATCH_SIZE=128`
5. Ensure the PDF files remain in `backend/data`.
6. Start MongoDB and the backend.
7. Call `POST /api/ingest` once. It will process PDFs not yet migrated into MongoDB. Subsequent calls skip unchanged PDFs.
8. Use `POST /api/ingest?force=true` only when you intentionally want to reprocess every local PDF.

## Notes and limitations
- This patch stores the source PDF in GridFS, so large PDFs are not constrained by MongoDB's 16 MB BSON document limit.
- Text-based PDF extraction is retained. Scanned PDFs still need an OCR stage; they are marked failed with an OCR-required message if no extractable text is found.
- MongoDB and MongoDB Atlas Vector Search are separate stores, so ingestion is retry-safe but not a single cross-database transaction. A failed ingestion is marked `failed`; rerunning ingestion cleans and rebuilds that document's records.
- The app's existing authentication, RBAC, audit/error logging, prompts, agent routing, calculator, Python MCP tools and response schemas are not intentionally changed.
- This patch does not include `.env`, `.venv`, user data outside the supplied backend archive, or a database dump.


## Persistent chat sessions and history

Chat persistence uses one MongoDB collection named `chat_history`. Each document represents one complete user chat session and contains a `messages` array with user questions and assistant answers (including tool, citations, steps, and timestamps). Every session is scoped to the authenticated MongoDB user ObjectId. The API supports creating, listing, loading, renaming and deleting sessions. `/api/chat` automatically creates a session when `session_id` is omitted and appends both sides of each turn to that same document. A one-time `migrate_chat_history.py` script copies legacy `chat_sessions` and `chat_messages` data into `chat_history` without deleting the legacy collections.

Frontend integration is required for a persistent chat sidebar: store the returned `session_id`, pass it in subsequent `/api/chat` requests, load `/api/chat/sessions` after login, and fetch `/api/chat/sessions/{session_id}` when a history item is selected. This backend-only patch does not modify the React frontend.

Collections and indexes are initialized at backend startup. Existing users, roles, permissions, prompts, audit logs and error logs are not altered.

## Voice I/O and modular extension points

See `VOICE_GUIDE.md`. Voice adapters live under `app/voice/`; the authenticated voice endpoints live under `app/api/routes/voice.py`. They call the same chat API as typed messages and do not execute MCP tools directly. Optional runtime dependencies are listed in `requirements-voice.txt`.

## Modular structure

- `app/api/routes/` contains HTTP route adapters (including the independent voice router).
- `app/voice/` contains STT, speech eligibility and TTS adapters; it does not call the agent or MCP.
- `app/services/`-style responsibilities remain in the existing focused modules (`auth.py`, `chat_service.py`, `logging_service.py`, `ingestion.py`).
- `app/schemas.py` owns API request/response schemas.
- Frontend API and voice transport helpers are in `src/services/` rather than embedded in the UI component.
