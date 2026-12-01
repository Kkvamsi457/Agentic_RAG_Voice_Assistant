from typing import Optional
import re
from fastapi import APIRouter, Depends, Request, status
from ... import auth
from ... import logging_service as app_logs
from ..dependencies import admin_user

router = APIRouter()

from ...schemas import RegisterRequest
@router.get("/api/users")
def list_users(user=Depends(admin_user)):
    result = []
    for item in auth.users.find({}).sort("username", 1):
        role = auth.roles.find_one({"_id": item.get("role_id")}) or {}
        result.append({
            "id": str(item["_id"]),
            "username": item.get("username", ""),
            "display_name": item.get("display_name", item.get("username", "")),
            "role_id": str(item["role_id"]) if item.get("role_id") else None,
            "role_code": role.get("code", ""),
            "role_name": role.get("name", "Unknown role"),
            "is_active": item.get("is_active", True),
            "created_at": item["created_at"].isoformat() if item.get("created_at") else None,
        })
    return {"users": result}


@router.post("/api/users", status_code=status.HTTP_201_CREATED)
def create_user(req: RegisterRequest, request: Request, user=Depends(admin_user)):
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


