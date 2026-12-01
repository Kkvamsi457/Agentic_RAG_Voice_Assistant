from typing import Optional
import re
from fastapi import APIRouter, Depends, Request, status
from ... import auth
from ... import logging_service as app_logs
from ..dependencies import admin_user

router = APIRouter()

@router.get("/api/roles")
def list_roles(user=Depends(admin_user)):
    result = []
    for role in auth.roles.find({}).sort("code", 1):
        result.append({
            "id": str(role["_id"]),
            "code": role.get("code", ""),
            "name": role.get("name", ""),
            "is_active": role.get("is_active", True),
        })
    return {"roles": result}


