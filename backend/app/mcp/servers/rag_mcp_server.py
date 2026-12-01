"""RAG MCP server backed by MongoDB Atlas Vector Search."""
from functools import lru_cache
from typing import Optional
import time
from pydantic import BaseModel, Field
from sentence_transformers import SentenceTransformer
from mcp.server.fastmcp import FastMCP
from app.core.config import EMBEDDING_MODEL, TOP_K, VECTOR_COLLECTION_NAME, VECTOR_INDEX_NAME, VECTOR_PATH
from app.core.database import db

mcp = FastMCP("Technical-Docs-RAG")
class DocumentChunk(BaseModel):
    text: str
    source_doc: str
    page_number: int
    section_heading: Optional[str] = None
    distance: float
class SearchResponse(BaseModel):
    results: list[DocumentChunk] = Field(default_factory=list)
    message: Optional[str] = None
    retrieval_ms: Optional[float] = None
@lru_cache(maxsize=1)
def _get_embedder() -> SentenceTransformer:
    print(f"[RAG] Loading embedding model: {EMBEDDING_MODEL}")
    return SentenceTransformer(EMBEDDING_MODEL)
@mcp.tool()
def search_documentation(query: str, top_k: int = TOP_K) -> SearchResponse:
    """Search technical documentation using MongoDB Atlas Vector Search."""
    started = time.perf_counter(); query = (query or "").strip()
    if not query: return SearchResponse(results=[], message="Search query is empty.")
    top_k = max(1, min(int(top_k), 20)); collection = db[VECTOR_COLLECTION_NAME]
    if collection.count_documents({"embedding": {"$exists": True}}) == 0:
        return SearchResponse(results=[], message="Atlas vector collection is empty. Run ingestion first.")
    vector = _get_embedder().encode(query, normalize_embeddings=True, convert_to_numpy=True, show_progress_bar=False).tolist()
    pipeline = [
      {"$vectorSearch": {"index": VECTOR_INDEX_NAME, "path": VECTOR_PATH, "queryVector": vector, "numCandidates": max(top_k*20,100), "limit": top_k}},
      {"$project": {"_id": 0, "text": 1, "source_doc": 1, "page_number": 1, "section_heading": 1, "score": {"$meta": "vectorSearchScore"}}}
    ]
    try:
        rows = [DocumentChunk(text=r.get("text", ""), source_doc=r.get("source_doc", ""), page_number=int(r.get("page_number",0)), section_heading=r.get("section_heading") or None, distance=1.0-float(r.get("score",0))) for r in collection.aggregate(pipeline)]
    except Exception as exc:
        return SearchResponse(results=[], message=f"Atlas Vector Search index '{VECTOR_INDEX_NAME}' is missing or misconfigured on '{VECTOR_COLLECTION_NAME}.{VECTOR_PATH}': {str(exc)[:350]}", retrieval_ms=round((time.perf_counter()-started)*1000,2))
    return SearchResponse(results=rows, message=None if rows else "No matching document chunks were found.", retrieval_ms=round((time.perf_counter()-started)*1000,2))
if __name__ == "__main__":
    _get_embedder(); mcp.run(transport="stdio")
