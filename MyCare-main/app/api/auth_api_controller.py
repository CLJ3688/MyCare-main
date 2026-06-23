from flask import Blueprint, request, session

from app.api.responses import error_response, success_response
from app.services.auth_service import (
    AuthService,
    AuthenticationError,
    ConflictError,
    ValidationError,
    serialize_user,
)


auth_api_bp = Blueprint("auth_api", __name__, url_prefix="/api/v1/auth")


@auth_api_bp.post("/register")
def register():
    try:
        user = AuthService().register(request.get_json(silent=True) or {})
    except ValidationError as error:
        return error_response("輸入資料不完整", 422, error.errors)
    except ConflictError as error:
        return error_response(str(error), 409)
    return success_response(serialize_user(user), "註冊成功", 201)


@auth_api_bp.post("/login")
def login():
    try:
        user = AuthService().authenticate(request.get_json(silent=True) or {})
    except AuthenticationError as error:
        return error_response(str(error), 401)
    session.clear()
    session["user_id"] = user.id
    return success_response(serialize_user(user), "登入成功")


@auth_api_bp.post("/logout")
def logout():
    session.clear()
    return success_response(None, "已登出")


@auth_api_bp.get("/session")
def current_session():
    user_id = session.get("user_id")
    if not user_id:
        return success_response({"authenticated": False}, "尚未登入")
    from app.repositories.user_repository import UserRepository

    user = UserRepository().get_by_id(user_id)
    if not user:
        session.clear()
        return success_response({"authenticated": False}, "尚未登入")
    return success_response(
        {"authenticated": True, "user": serialize_user(user)},
        "已登入",
    )
