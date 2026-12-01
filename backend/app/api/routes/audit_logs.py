from typing import Optional
import re
from fastapi import APIRouter, Depends, Request, status
from ... import auth
from ... import logging_service as app_logs
from ..dependencies import admin_user

router = APIRouter()

@router.get("/api/admin/audit-logs")
def list_audit_logs(
    user=Depends(admin_user), event_code: Optional[str] = None,
    username: Optional[str] = None, entity_id: Optional[str] = None,
    limit: int = 50, offset: int = 0,
):
    limit = max(1, min(limit, 200))
    offset = max(0, offset)
    query = {}
    if event_code: query["eventCode"] = event_code
    if username: query["actor.username"] = {"$regex": re.escape(username), "$options": "i"}
    if entity_id: query["entity.id"] = entity_id
    cursor = app_logs.audit_logs.find(query).sort("_id", -1).skip(offset).limit(limit)
    return {"items": [app_logs.serialize_log(x) for x in cursor],
            "total": app_logs.audit_logs.count_documents(query), "limit": limit, "offset": offset}


@router.get("/api/admin/audit-logs/events")
def list_audit_event_registry(user=Depends(admin_user)):
    return {"items": list(app_logs.log_master.find({}, {"_id": 0}).sort("eventCode", 1))}


