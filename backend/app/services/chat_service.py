"""Single-collection MongoDB persistence for complete chat conversations.

Each document in ``chat_history`` represents exactly one chat session.
All user questions and assistant answers are embedded in that document's
``messages`` array in chronological order.
"""

from datetime import datetime, timezone
from typing import Optional

from bson import ObjectId
from fastapi import HTTPException

from .. import auth

# One collection only: one MongoDB document per complete chat session.
chat_history = auth.db["chat_history"]


def _now():
    return datetime.now(timezone.utc)


def _user_oid(user):
    try:
        return ObjectId(user["id"])
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid authenticated user.") from exc


def _session_oid(session_id: str):
    try:
        return ObjectId(session_id)
    except Exception:
        raise HTTPException(status_code=404, detail="Chat session not found.")


def _serialize_message(item, session_id):
    message_id = item.get("message_id")
    return {
        "id": str(message_id) if message_id else None,
        "session_id": str(session_id),
        "role": item.get("role", "user"),
        "content": item.get("content", ""),
        "tool": item.get("tool"),
        "tool_label": item.get("tool_label"),
        "citations": item.get("citations", []),
        "steps": item.get("steps", []),
        "metadata": item.get("metadata", {}),
        "created_at": item.get("created_at").isoformat()
        if item.get("created_at") else None,
    }


def _serialize_session(item):
    return {
        "id": str(item.get("session_id") or item["_id"]),
        "session_id": str(item.get("session_id") or item["_id"]),
        "title": item.get("title", "New chat"),
        "created_at": item.get("created_at").isoformat()
        if item.get("created_at") else None,
        "updated_at": item.get("updated_at").isoformat()
        if item.get("updated_at") else None,
        "last_message_at": item.get("last_message_at").isoformat()
        if item.get("last_message_at") else None,
        "message_count": item.get("message_count", len(item.get("messages", []))),
    }


def initialize_chat_storage():
    """Create indexes for the single chat_history collection."""
    chat_history.create_index([("session_id", 1)], unique=True)
    chat_history.create_index([("user_id", 1), ("updated_at", -1)])
    chat_history.create_index([("user_id", 1), ("created_at", -1)])


def create_chat_session(user, title: Optional[str] = None):
    """Create one document that will hold the entire chat conversation."""
    now = _now()
    title = (title or "New chat").strip()[:160] or "New chat"
    doc_id = ObjectId()
    session_id = str(doc_id)

    doc = {
        "_id": doc_id,
        "session_id": session_id,
        "user_id": _user_oid(user),
        "username": user.get("username"),
        # Preserve the application's RBAC role separately from message roles.
        "user_role": user.get("role") or user.get("role_code"),
        "title": title,
        "messages": [],
        "created_at": now,
        "updated_at": now,
        "last_message_at": None,
        "message_count": 0,
        "is_deleted": False,
    }
    chat_history.insert_one(doc)
    return _serialize_session(doc)


def get_owned_chat_session(session_id: str, user):
    oid = _session_oid(session_id)
    item = chat_history.find_one({
        "_id": oid,
        "user_id": _user_oid(user),
        "is_deleted": {"$ne": True},
    })
    if not item:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return _serialize_session(item)


def list_user_chat_sessions(user, limit: int = 50, offset: int = 0):
    limit = max(1, min(int(limit), 100))
    offset = max(0, int(offset))
    query = {"user_id": _user_oid(user), "is_deleted": {"$ne": True}}
    cursor = chat_history.find(query).sort("updated_at", -1).skip(offset).limit(limit)
    return {
        "items": [_serialize_session(item) for item in cursor],
        "total": chat_history.count_documents(query),
        "limit": limit,
        "offset": offset,
    }


def save_chat_message(
    session_id: str,
    user,
    role: str,
    content: str,
    tool: Optional[str] = None,
    tool_label: Optional[str] = None,
    citations=None,
    steps=None,
    metadata=None,
):
    """Append a question/answer to its one parent chat_history document."""
    if role not in {"user", "assistant", "system"}:
        raise ValueError("Unsupported chat message role.")

    oid = _session_oid(session_id)
    user_oid = _user_oid(user)
    now = _now()
    session = chat_history.find_one({
        "_id": oid,
        "user_id": user_oid,
        "is_deleted": {"$ne": True},
    })
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found.")

    embedded_message = {
        "message_id": ObjectId(),
        "role": role,
        "content": str(content),
        "tool": tool,
        "tool_label": tool_label,
        "citations": citations or [],
        "steps": steps or [],
        "created_at": now,
        "metadata": metadata or {},
    }

    update = {
        "$push": {"messages": embedded_message},
        "$set": {"updated_at": now, "last_message_at": now},
        "$inc": {"message_count": 1},
    }
    if role == "user" and session.get("message_count", 0) == 0:
        update["$set"]["title"] = " ".join(str(content).split())[:80] or "New chat"

    result = chat_history.update_one(
        {"_id": oid, "user_id": user_oid, "is_deleted": {"$ne": True}},
        update,
    )
    if not result.matched_count:
        raise HTTPException(status_code=404, detail="Chat session not found.")

    return _serialize_message(embedded_message, session_id)


def list_session_messages(session_id: str, user, limit: int = 100, before: Optional[str] = None):
    """Read messages from the session document, not from another collection."""
    oid = _session_oid(session_id)
    user_oid = _user_oid(user)
    session = chat_history.find_one({
        "_id": oid,
        "user_id": user_oid,
        "is_deleted": {"$ne": True},
    }, {"messages": 1})
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found.")

    messages = session.get("messages", [])
    if before:
        try:
            before_oid = ObjectId(before)
            before_index = next(
                (i for i, message in enumerate(messages)
                 if message.get("message_id") == before_oid),
                None,
            )
            if before_index is not None:
                messages = messages[:before_index]
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid before cursor.")

    limit = max(1, min(int(limit), 200))
    selected = messages[-limit:]
    return [_serialize_message(message, session_id) for message in selected]


def get_session_history(session_id: str, user, limit: int = 6):
    messages = list_session_messages(session_id, user, limit=limit)
    return [
        {"role": item["role"], "content": item["content"]}
        for item in messages
        if item["role"] in {"user", "assistant"} and item.get("content")
    ]


def rename_chat_session(session_id: str, user, title: str):
    oid = _session_oid(session_id)
    clean_title = " ".join(title.split())[:160]
    if not clean_title:
        raise HTTPException(status_code=422, detail="Session title cannot be empty.")
    result = chat_history.update_one(
        {"_id": oid, "user_id": _user_oid(user), "is_deleted": {"$ne": True}},
        {"$set": {"title": clean_title, "updated_at": _now()}},
    )
    if not result.matched_count:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return {"id": session_id, "title": clean_title, "message": "Chat session renamed."}


def delete_chat_session(session_id: str, user):
    """Delete one session document; its embedded messages go with it."""
    oid = _session_oid(session_id)
    result = chat_history.delete_one({"_id": oid, "user_id": _user_oid(user)})
    if not result.deleted_count:
        raise HTTPException(status_code=404, detail="Chat session not found.")
