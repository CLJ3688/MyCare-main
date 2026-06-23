from functools import wraps

from flask import g, session

from app.api.responses import error_response
from app.repositories.user_repository import UserRepository


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        user_id = session.get("user_id")
        user = UserRepository().get_by_id(user_id) if user_id else None
        if not user or user.status != "active":
            return error_response("請先登入", 401)
        g.current_user = user
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if g.current_user.role not in roles:
                return error_response("沒有權限執行此操作", 403)
            return view(*args, **kwargs)

        return wrapped

    return decorator

