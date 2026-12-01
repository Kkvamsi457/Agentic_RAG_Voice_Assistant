from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ... import auth
from ... import logging_service as app_logs
from ...schemas import (
    ChatRequest,
    ChatResponse,
    RouteRequest,
    RouteResponse,
    ChatSessionCreate,
    ChatSessionUpdate,
)
from ...chat_service import (
    create_chat_session,
    get_owned_chat_session,
    list_user_chat_sessions,
    list_session_messages,
    save_chat_message,
    rename_chat_session,
    delete_chat_session,
    get_session_history,
)
from ...agent import answer, route, TOOL_LABELS

router = APIRouter()


@router.post("/api/route", response_model=RouteResponse)
def route_query(req: RouteRequest, request: Request, user=Depends(auth.current_user)):
    try:
        plan = route(req.message, req.history)
        return {
            "tool": plan["tool"],
            "tool_label": TOOL_LABELS[plan["tool"]],
            "reason": plan.get("reason", ""),
            "input": plan.get("input") or req.message,
        }
    except Exception as exc:
        app_logs.log_error(
            "ERR.ATLAS.API.ROUTE.ROUTING_FAILED",
            "Agent route operation failed",
            actor=user,
            request=request,
            trace_id=getattr(request.state, "trace_id", None),
            source_name="route_query",
            exc=exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to route this request.",
        ) from exc


@router.post("/api/chat/sessions", status_code=status.HTTP_201_CREATED)
def create_session(req: ChatSessionCreate, user=Depends(auth.current_user)):
    """Create a persistent, user-owned chat session."""
    return create_chat_session(user, req.title)


@router.get("/api/chat/sessions")
def get_chat_sessions(limit: int = 50, offset: int = 0, user=Depends(auth.current_user)):
    """List only the signed-in user's chat sessions."""
    return list_user_chat_sessions(user, limit=limit, offset=offset)


@router.get("/api/chat/sessions/{session_id}")
def get_chat_session(
    session_id: str,
    limit: int = 100,
    before: Optional[str] = None,
    user=Depends(auth.current_user),
):
    """Fetch a session and its messages, with ownership enforcement."""
    session = get_owned_chat_session(session_id, user)
    return {
        "session": session,
        "messages": list_session_messages(session_id, user, limit=limit, before=before),
    }


@router.patch("/api/chat/sessions/{session_id}")
def update_chat_session(session_id: str, req: ChatSessionUpdate, user=Depends(auth.current_user)):
    get_owned_chat_session(session_id, user)
    return rename_chat_session(session_id, user, req.title)


@router.delete("/api/chat/sessions/{session_id}")
def remove_chat_session(session_id: str, user=Depends(auth.current_user)):
    get_owned_chat_session(session_id, user)
    delete_chat_session(session_id, user)
    return {"message": "Chat session deleted."}


@router.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, request: Request, user=Depends(auth.current_user)):
    """Answer a message and persist user/assistant turns and voice metadata."""
    if req.input_mode not in {"text", "voice"}:
        raise HTTPException(status_code=422, detail="input_mode must be 'text' or 'voice'.")
    if req.input_mode == "voice" and not req.stt_metadata:
        raise HTTPException(status_code=422, detail="Voice messages must include STT metadata.")

    session_id = req.session_id
    try:
        if session_id:
            get_owned_chat_session(session_id, user)
        else:
            created = create_chat_session(user, title=req.message[:80])
            session_id = created["id"]

        history = get_session_history(session_id, user, limit=6)
        if not history and req.history:
            history = req.history[-6:]

        stt_metadata = req.stt_metadata or {}
        user_metadata = {"input_mode": req.input_mode}
        if req.input_mode == "voice":
            user_metadata["stt"] = {
                "transcript": stt_metadata.get("transcript") or req.message,
                "language": stt_metadata.get("language"),
                "requested_language": stt_metadata.get("requested_language"),
                "duration_sec": stt_metadata.get("duration_sec"),
                "processing_time_sec": stt_metadata.get("processing_time_sec"),
                "model": stt_metadata.get("model"),
                "stt_provider": stt_metadata.get("stt_provider"),
                "status": stt_metadata.get("status", "success"),
            }

        save_chat_message(
            session_id,
            user,
            role="user",
            content=req.message,
            metadata=user_metadata,
        )

        result = await answer(req.message, history, req.selected_tool)
        save_chat_message(
            session_id,
            user,
            role="assistant",
            content=result.get("answer", ""),
            tool=result.get("tool"),
            tool_label=result.get("tool_label"),
            citations=result.get("citations", []),
            steps=result.get("steps", []),
        )
        result["session_id"] = session_id

        app_logs.log_event(
            "LOG.ATLAS.CHAT.INPUT",
            "Chat input processed",
            actor=user,
            values={
                "input_mode": req.input_mode,
                "stt_model": stt_metadata.get("model") if req.input_mode == "voice" else None,
                "stt_language": stt_metadata.get("language") if req.input_mode == "voice" else None,
                "stt_duration_sec": stt_metadata.get("duration_sec") if req.input_mode == "voice" else None,
                "transcript": req.message if req.input_mode == "voice" else None,
                "tool": result.get("tool"),
                "live_web_search_used": result.get("web_search_used", False),
                "live_web_sources_count": result.get("web_sources_count", 0),
                "execution_steps": result.get("steps", []),
                "status": "success",
            },
            request=request,
            trace_id=getattr(request.state, "trace_id", None),
        )
        return result
    except HTTPException:
        raise
    except Exception as exc:
        app_logs.log_error(
            "ERR.ATLAS.API.CHAT.ANSWER_FAILED",
            "Chat answer operation failed",
            actor=user,
            request=request,
            trace_id=getattr(request.state, "trace_id", None),
            source_name="chat",
            exc=exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate a response. Please try again.",
        ) from exc
