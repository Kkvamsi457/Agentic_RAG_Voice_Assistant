"""Compatibility router combining the modular admin endpoints."""
from fastapi import APIRouter
from .users import router as users_router
from .roles import router as roles_router
from .audit_logs import router as audit_logs_router
from .error_logs import router as error_logs_router
router = APIRouter()
for _router in (users_router, roles_router, audit_logs_router, error_logs_router):
    router.include_router(_router)
