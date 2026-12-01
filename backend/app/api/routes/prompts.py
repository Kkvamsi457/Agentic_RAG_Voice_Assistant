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

@router.get("/api/prompts")
def list_prompts(user=Depends(admin_user)):
    return {
        "prompts": [
            {
                "id": str(p["_id"]),
                "code": p["code"],
                "name": p["name"],
                "category": p.get("category", "general"),
                "content": p["content"],
                "is_active": p.get("is_active", True),
                "updated_at": (
                    p["updated_at"].isoformat()
                    if p.get("updated_at")
                    else None
                ),
            }
            for p in auth.prompts.find({}).sort("code", 1)
        ]
    }

@router.post(
    "/api/prompts",
    status_code=status.HTTP_201_CREATED,
)
def create_prompt(
    req: PromptCreate,
    request: Request,
    user=Depends(prompt_create_user),
):
    now = datetime.now(timezone.utc)
    doc = (
        req.model_dump()
        if hasattr(req, "model_dump")
        else req.dict()
    )

    doc.update({
        "created_at": now,
        "updated_at": now,
        "created_by": user["id"],
    })

    try:
        result = auth.prompts.insert_one(doc)
    except Exception as exc:
        if "duplicate" in str(exc).lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A prompt with this code already exists.",
            )
        raise

    app_logs.log_event(
        "LOG.ATLAS.PROMPT.CREATE", "Prompt created", actor=user,
        entity={"type": "prompt", "id": str(result.inserted_id)},
        values={"code": doc.get("code")}, request=request,
        trace_id=getattr(request.state, "trace_id", None),
    )
    return {"id": str(result.inserted_id), "message": "Prompt created."}

@router.get("/api/prompts/{prompt_id}")
def get_prompt(prompt_id: str, user=Depends(admin_user)):
    try:
        oid = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    p = auth.prompts.find_one({"_id": oid})

    if not p:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    return {
        "id": str(p["_id"]),
        "code": p["code"],
        "name": p["name"],
        "category": p.get("category", "general"),
        "content": p["content"],
        "is_active": p.get("is_active", True),
    }

@router.put("/api/prompts/{prompt_id}")
def update_prompt(
    prompt_id: str,
    req: PromptUpdate,
    request: Request,
    user=Depends(prompt_update_user),
):
    try:
        oid = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    changes = (
        req.model_dump(exclude_unset=True)
        if hasattr(req, "model_dump")
        else req.dict(exclude_unset=True)
    )

    if not changes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No changes supplied.",
        )

    changes["updated_at"] = datetime.now(timezone.utc)

    result = auth.prompts.update_one(
        {"_id": oid},
        {"$set": changes},
    )

    if not result.matched_count:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    app_logs.log_event(
        "LOG.ATLAS.PROMPT.UPDATE", "Prompt updated", actor=user,
        entity={"type": "prompt", "id": prompt_id},
        values={"changed_fields": sorted(k for k in changes if k != "updated_at")},
        request=request, trace_id=getattr(request.state, "trace_id", None),
    )
    return {"message": "Prompt updated."}

@router.delete("/api/prompts/{prompt_id}")
def delete_prompt(
    prompt_id: str,
    request: Request,
    user=Depends(prompt_delete_user),
):
    try:
        oid = ObjectId(prompt_id)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    result = auth.prompts.delete_one({"_id": oid})

    if not result.deleted_count:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Prompt not found.",
        )

    app_logs.log_event(
        "LOG.ATLAS.PROMPT.DELETE", "Prompt deleted", actor=user,
        entity={"type": "prompt", "id": prompt_id}, request=request,
        trace_id=getattr(request.state, "trace_id", None),
    )
    return {"message": "Prompt deleted."}
