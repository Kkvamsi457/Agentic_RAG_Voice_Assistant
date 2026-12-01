
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pymongo.errors import DuplicateKeyError

from .config import BASE_DIR
from .core.database import client, db, users, roles, permissions, prompts
from .core.security import hash_password, verify_password, _issue_token, _decode_token
from .core.config import SECRET, TOKEN_TTL
from dotenv import load_dotenv

load_dotenv(BASE_DIR / ".env", override=True)


# Registers HTTP Bearer authentication in FastAPI's OpenAPI schema.
# Swagger UI will show the Authorize button.
bearer_scheme = HTTPBearer(auto_error=False)










def seed_database():
    if not SECRET or len(SECRET) < 32:
        raise RuntimeError(
            "AUTH_SECRET_KEY must be set to a random value of at least "
            "32 characters in backend/.env"
        )
    if TOKEN_TTL <= 0:
        raise RuntimeError("AUTH_TOKEN_TTL_SECONDS must be a positive number.")

    roles.create_index("code", unique=True)
    users.create_index("username", unique=True)
    permissions.create_index("code", unique=True)
    prompts.create_index("code", unique=True)

    # Safely migrate the two original role codes while preserving their MongoDB
    # ObjectIds, user.role_id references, and permission.role_id references.
    # Role authorization is based on permission grants, never on a magic code.
    for old_code, new_code in (("admin", "001"), ("user", "002")):
        old_role = roles.find_one({"code": old_code})
        if old_role and not roles.find_one({"code": new_code}):
            roles.update_one(
                {"_id": old_role["_id"]},
                {"$set": {"code": new_code}},
            )

    roles.update_one(
        {"code": "001"},
        {"$setOnInsert": {"code": "001", "name": "Administrator", "is_active": True}},
        upsert=True,
    )
    roles.update_one(
        {"code": "002"},
        {"$setOnInsert": {"code": "002", "name": "User", "is_active": True}},
        upsert=True,
    )

    admin_role = roles.find_one({"code": "001"})
    user_role = roles.find_one({"code": "002"})

    admin_grants = {
        "prompts.read": True,
        "prompts.create": True,
        "prompts.update": True,
        "prompts.delete": True,
        "users.read": True,
        "users.create": True,
        "roles.read": True,
    }
    user_grants = {
        "prompts.read": False,
        "prompts.create": False,
        "prompts.update": False,
        "prompts.delete": False,
        "users.read": False,
        "users.create": False,
        "roles.read": False,
    }

    for role, grants in ((admin_role, admin_grants), (user_role, user_grants)):
        permissions.update_one(
            {"role_id": role["_id"]},
            {
                "$set": {
                    "code": f"{role['code']}_permissions",
                    "role_id": role["_id"],
                    "grants": grants,
                }
            },
            upsert=True,
        )

    username = os.getenv("ADMIN_USERNAME", "admin").strip()
    password = os.getenv("ADMIN_PASSWORD", "")
    if not password:
        raise RuntimeError("Set ADMIN_PASSWORD in backend/.env")

    existing = users.find_one({"username": username})
    if existing is None:
        users.insert_one({
            "username": username,
            "display_name": username,
            "password_hash": hash_password(password),
            "role_id": admin_role["_id"],
            "is_active": True,
            "created_at": datetime.now(timezone.utc),
        })

    # Add role_id to legacy users without overwriting existing IDs or passwords.
    for legacy in users.find({"role_id": {"$exists": False}}):
        old_code = str(legacy.get("role", "002")).lower()
        target = admin_role if old_code in {"admin", "001"} else user_role
        if target:
            users.update_one(
                {"_id": legacy["_id"]},
                {"$set": {"role_id": target["_id"]}},
            )


def authenticate(username: str, password: str):
    user = users.find_one(
        {"username": username.strip(), "is_active": True}
    )
    if not user or not verify_password(
        password, user.get("password_hash", "")
    ):
        return None

    role = roles.find_one(
        {"_id": user.get("role_id"), "is_active": True}
    )
    if not role:
        return None

    user["role_code"] = role["code"]
    user["role_name"] = role["name"]
    return user


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
):
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please sign in.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = _decode_token(credentials.credentials)
    if not claims:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        oid = ObjectId(claims["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token.",
        )

    user = users.find_one({"_id": oid, "is_active": True})
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is inactive or no longer exists.",
        )

    role = roles.find_one(
        {"_id": user.get("role_id"), "is_active": True}
    )
    if not role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your role is inactive.",
        )

    grant = permissions.find_one({"role_id": role["_id"]}) or {}
    grants = grant.get("grants", {})
    return {
        "id": str(user["_id"]),
        "username": user["username"],
        "display_name": user.get("display_name", user["username"]),
        "role_id": str(role["_id"]),
        "role_code": role["code"],
        "role_name": role["name"],
        "is_admin": bool(grants.get("prompts.read", False)),
    }


def require_admin(user=None, action="read"):
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Please sign in.",
        )

    try:
        role_id = ObjectId(user["role_id"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user role.",
        )

    grant = permissions.find_one({"role_id": role_id})
    allowed = bool(
        grant
        and grant.get("grants", {}).get(f"prompts.{action}", False)
    )

    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Forbidden: you do not have access to prompts.",
        )

    return user


def register_user(
    username: str,
    password: str,
    display_name: str,
    role_id: str | None = None,
    role_code: str | None = None,
):
    username = username.strip()
    display_name = display_name.strip()

    if not username or not password or not display_name:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Username, password and display name are required.",
        )

    role = None
    if role_id:
        try:
            role = roles.find_one({"_id": ObjectId(role_id), "is_active": True})
        except Exception:
            role = None
    elif role_code:
        role = roles.find_one({"code": role_code.strip(), "is_active": True})
    else:
        role = roles.find_one({"code": "002", "is_active": True})

    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The selected role does not exist or is inactive.",
        )

    now = datetime.now(timezone.utc)
    document = {
        "username": username,
        "display_name": display_name,
        "password_hash": hash_password(password),
        "role_id": role["_id"],
        "is_active": True,
        "created_at": now,
    }
    try:
        result = users.insert_one(document)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this username already exists.",
        )

    return {
        "id": str(result.inserted_id),
        "username": username,
        "display_name": display_name,
        "role_id": str(role["_id"]),
        "role_code": role["code"],
        "role_name": role["name"],
        "message": "User registered successfully.",
    }


def get_prompt(code: str) -> str:
    """Fetch an active prompt from MongoDB; never use embedded fallback text."""
    try:
        item = prompts.find_one({"code": code, "is_active": True})
    except Exception as exc:
        raise RuntimeError(
            f"Unable to load prompt '{code}' from MongoDB: {exc}"
        ) from exc

    if (
        not item
        or not isinstance(item.get("content"), str)
        or not item["content"].strip()
    ):
        raise RuntimeError(
            f"Required active prompt '{code}' is missing from MongoDB. "
            "Run `python seed_prompts.py` from the backend folder."
        )

    return item["content"]


def _issue(user):
    return _issue_token(user)
