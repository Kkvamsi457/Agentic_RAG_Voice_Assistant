"""Authentication use-cases; compatibility facade over auth domain."""
from ..auth import authenticate, register_user, current_user, require_admin, seed_database
__all__ = ["authenticate", "register_user", "current_user", "require_admin", "seed_database"]
