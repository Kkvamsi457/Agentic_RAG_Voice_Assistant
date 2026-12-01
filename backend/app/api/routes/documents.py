from datetime import datetime, timezone
from typing import Optional
import re
from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request, status
from ... import auth
from ... import logging_service as app_logs
from ...schemas import (LoginRequest, RegisterRequest, PromptCreate, PromptUpdate, ChatRequest, ChatResponse, RouteRequest, RouteResponse, ChatSessionCreate, ChatSessionUpdate)
from ...chat_service import (create_chat_session, get_owned_chat_session, list_user_chat_sessions, list_session_messages, save_chat_message, rename_chat_session, delete_chat_session, get_session_history)
from ...agent import answer, route, TOOL_LABELS
from ...ingestion import ingest_documents
from ...config import DATA_DIR
from ..dependencies import admin_user, prompt_create_user, prompt_update_user, prompt_delete_user

router = APIRouter()

@router.post("/api/ingest")
def run_ingest(
    request: Request,
    force: bool = False,
    user=Depends(admin_user),
):
    """Incrementally ingest local PDFs; force=True reprocesses each PDF in place."""
    try:
        report = ingest_documents(force=force)
        return {
            "status": "ok",
            "chunks": report["chunks_total"],
            **report,
        }
    except Exception as exc:
        app_logs.log_error(
            "ERR.ATLAS.API.INGEST.INGESTION_FAILED", "Document ingestion operation failed",
            actor=user, request=request, trace_id=getattr(request.state, "trace_id", None),
            source_name="run_ingest", exc=exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Document ingestion failed.",
        )

@router.get("/api/documents")
def documents(user=Depends(auth.current_user)):
    """Return document names from MongoDB, with local-file fallback for pre-ingestion PDFs."""
    stored = list(
        auth.db.documents.find(
            {"is_deleted": {"$ne": True}},
            {"filename": 1, "_id": 0},
        ).sort("filename", 1)
    )
    names = [item["filename"] for item in stored if item.get("filename")]
    if not names:
        names = sorted(path.name for path in DATA_DIR.glob("*.pdf"))
    return {"documents": names}

@router.get("/api/documents/status")
def document_status(user=Depends(auth.current_user)):
    """Return persisted ingestion status without exposing file contents."""
    items = auth.db.documents.find(
        {"is_deleted": {"$ne": True}},
        {
            "filename": 1,
            "status": 1,
            "total_pages": 1,
            "total_chunks": 1,
            "file_size": 1,
            "embedding_model": 1,
            "updated_at": 1,
            "ingested_at": 1,
            "error": 1,
        },
    ).sort("filename", 1)

    return {
        "documents": [
            {
                **{
                    key: value
                    for key, value in item.items()
                    if key != "_id"
                },
                "id": str(item["_id"]),
            }
            for item in items
        ]
    }
