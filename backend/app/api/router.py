"""Central API router registry."""
from fastapi import APIRouter
from .routes.auth import router as auth_router
from .routes.users import router as users_router
from .routes.roles import router as roles_router
from .routes.audit_logs import router as audit_logs_router
from .routes.error_logs import router as error_logs_router
from .routes.prompts import router as prompts_router
from .routes.chat import router as chat_router
from .routes.documents import router as documents_router
from .routes.voice import router as voice_router

api_router = APIRouter()
for _router in (auth_router, users_router, roles_router, audit_logs_router, error_logs_router, prompts_router, chat_router, documents_router, voice_router):
    api_router.include_router(_router)
