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

@router.get("/api/health")
def health():
    return {"status": "ok"}

@router.post("/api/auth/login")
def login(req: LoginRequest, request: Request):
    user = auth.authenticate(req.username, req.password)

    if not user:
        app_logs.log_error(
            "ERR.ATLAS.AUTH.LOGIN.INVALID_CREDENTIALS",
            "Authentication failed for supplied credentials",
            request=request, trace_id=getattr(request.state, "trace_id", None),
            severity="MEDIUM", source_name="login",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password.",
        )

    token = auth._issue(user)
    role = user.get("role_name") or user.get("role_code")
    app_logs.log_event(
        "LOG.ATLAS.USER.LOGIN", "User signed in",
        actor={"id": str(user["_id"]), "username": user["username"],
               "display_name": user.get("display_name"), "role_name": role},
        entity={"type": "user", "id": str(user["_id"])},
        request=request, trace_id=getattr(request.state, "trace_id", None),
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": str(user["_id"]),
            "username": user["username"],
            "display_name": user.get(
                "display_name", user["username"]
            ),
            "role_code": user["role_code"],
            "role_name": user["role_name"],
            "is_admin": bool((auth.permissions.find_one({"role_id": user["role_id"]}, {"grants.prompts.read": 1}) or {}).get("grants", {}).get("prompts.read", False)),
        },
    }

@router.get("/api/auth/me")
def me(user=Depends(auth.current_user)):
    return user

@router.post(
    "/api/auth/register",
    status_code=status.HTTP_201_CREATED,
)
def register(req: RegisterRequest, request: Request, user=Depends(admin_user)):
    """
    Register a new user. Only an authenticated account with
    the prompts.read admin permission can use this endpoint.
    """
    created = auth.register_user(
        username=req.username, password=req.password,
        display_name=req.display_name, role_id=req.role_id, role_code=req.role_code,
    )
    app_logs.log_event(
        "LOG.ATLAS.USER.CREATE", "User created",
        actor=user, entity={"type": "user", "id": created["id"]},
        values={"username": created["username"], "role_code": created["role_code"]},
        request=request, trace_id=getattr(request.state, "trace_id", None),
    )
    return created
