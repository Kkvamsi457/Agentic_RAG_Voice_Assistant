from typing import Optional
import re
from fastapi import APIRouter, Depends, Request, status
from ... import auth
from ... import logging_service as app_logs
from ..dependencies import admin_user

router = APIRouter()

@router.get("/api/admin/error-logs")
def list_error_logs(
    user=Depends(admin_user), error_code: Optional[str] = None,
    severity: Optional[str] = None, limit: int = 50, offset: int = 0,
):
    limit = max(1, min(limit, 200))
    offset = max(0, offset)
    query = {}
    if error_code: query["errorCode"] = error_code
    if severity: query["errorSeverity"] = severity.upper()
    cursor = app_logs.error_logs.find(query, {"stack": 0}).sort("_id", -1).skip(offset).limit(limit)
    return {"items": [app_logs.serialize_log(x) for x in cursor],
            "total": app_logs.error_logs.count_documents(query), "limit": limit, "offset": offset}


@router.get("/api/admin/error-logs/registry")
def list_error_registry(user=Depends(admin_user)):
    return {"items": list(app_logs.error_master.find({}, {"_id": 0, "devMessage": 0}).sort("errorCode", 1))}


