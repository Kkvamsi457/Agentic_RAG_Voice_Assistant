"""Shared authentication dependencies for FastAPI endpoints."""
from ..auth import current_user, require_admin

__all__ = ["current_user", "require_admin"]
