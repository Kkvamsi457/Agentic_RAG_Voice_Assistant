# Atlas Agentic RAG — Modular, OpenAI Voice APIs, MongoDB Atlas

- MongoDB Atlas is the application's persistent database.
- MongoDB Atlas Vector Search indexes embeddings stored in `document_chunks.embedding`.
- OpenAI Audio API is used for speech-to-text and text-to-speech.
- Ollama remains the local LLM for agent reasoning.
- Sentence Transformers remains the local embedding generator; generated vectors are persisted and searched in Atlas.

## Setup
1. Configure Atlas and create the vector index using `backend/ATLAS_VECTOR_SEARCH_SETUP.md`.
2. Copy `backend/.env.example` to `backend/.env` and set Atlas URI, DB name, authentication secrets, and `OPENAI_API_KEY`.
3. Install backend requirements and start with `python run.py`.
4. Install frontend packages with `npm install`, then run `npm run dev`.

See `backend/MONGODB_ATLAS_MIGRATION.md` before moving existing local database contents. See `backend/VOICE_GUIDE.md` for cloud voice API configuration.
