from .. import auth
from fastapi import Depends

def admin_user(user=Depends(auth.current_user)):
    return auth.require_admin(user, "read")

def prompt_create_user(user=Depends(auth.current_user)):
    return auth.require_admin(user, "create")

def prompt_update_user(user=Depends(auth.current_user)):
    return auth.require_admin(user, "update")

def prompt_delete_user(user=Depends(auth.current_user)):
    return auth.require_admin(user, "delete")
