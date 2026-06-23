from flask import Blueprint, g, request

from app.api.decorators import login_required
from app.api.responses import error_response, success_response
from app.repositories.user_repository import UserRepository
from app.services.auth_service import (
    AuthService,
    AuthenticationError,
    ValidationError,
    serialize_user,
)


profile_api_bp = Blueprint("profile_api", __name__, url_prefix="/api/v1/profile")


@profile_api_bp.get("")
@login_required
def get_profile():
    return success_response(serialize_user(g.current_user), "取得個人資料")


@profile_api_bp.patch("")
@login_required
def update_profile():
    payload = request.get_json(silent=True) or {}
    display_name = str(payload.get("displayName", "")).strip()
    if not display_name:
        return error_response(
            "輸入資料有誤", 422, {"displayName": ["請輸入姓名或暱稱"]}
        )
    g.current_user.display_name = display_name
    g.current_user.phone = str(payload.get("phone", "")).strip() or None
    UserRepository().save(g.current_user)
    return success_response(serialize_user(g.current_user), "個人資料已更新")


@profile_api_bp.patch("/password")
@login_required
def change_password():
    payload = request.get_json(silent=True) or {}
    try:
        AuthService().change_password(g.current_user, payload)
    except ValidationError as error:
        return error_response("密碼資料驗證失敗", 422, error.errors)
    except AuthenticationError as error:
        return error_response(str(error), 400)
    return success_response(None, "密碼已更新")


@profile_api_bp.post("/export")
@login_required
def export_profile():
    from app.repositories.conversation_repository import ConversationRepository
    from app.services.chat_service import serialize_conversation

    conversations = ConversationRepository().list_for_user(g.current_user.id)
    return success_response(
        {
            "profile": serialize_user(g.current_user),
            "conversations": [
                serialize_conversation(item, include_messages=True)
                for item in conversations
            ],
        },
        "資料匯出完成",
    )
