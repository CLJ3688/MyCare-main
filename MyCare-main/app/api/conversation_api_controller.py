from flask import Blueprint, g, request

from app.api.decorators import login_required
from app.api.responses import error_response, success_response
from app.models.entities import utc_now
from app.repositories.conversation_repository import ConversationRepository
from app.services.chat_service import (
    DEFAULT_CONVERSATION_TITLE,
    ChatService,
    serialize_conversation,
    serialize_message,
)


conversation_api_bp = Blueprint(
    "conversation_api", __name__, url_prefix="/api/v1/conversations"
)


@conversation_api_bp.get("")
@login_required
def list_conversations():
    items = ConversationRepository().list_for_user(g.current_user.id)
    return success_response([serialize_conversation(item) for item in items])


@conversation_api_bp.post("")
@login_required
def create_conversation():
    payload = request.get_json(silent=True) or {}
    title = str(payload.get("title", DEFAULT_CONVERSATION_TITLE)).strip()
    item = ConversationRepository().create(
        g.current_user.id, title or DEFAULT_CONVERSATION_TITLE
    )
    return success_response(serialize_conversation(item), "已建立諮詢", 201)


@conversation_api_bp.get("/<int:conversation_id>")
@login_required
def get_conversation(conversation_id):
    item = ConversationRepository().get_for_user(
        conversation_id, g.current_user.id
    )
    if not item:
        return error_response("找不到諮詢紀錄", 404)
    return success_response(serialize_conversation(item, include_messages=True))


@conversation_api_bp.patch("/<int:conversation_id>")
@login_required
def update_conversation(conversation_id):
    repository = ConversationRepository()
    item = repository.get_for_user(conversation_id, g.current_user.id)
    if not item:
        return error_response("找不到諮詢紀錄", 404)
    title = str((request.get_json(silent=True) or {}).get("title", "")).strip()
    if not title:
        return error_response("標題不可為空", 422)
    item.title = title[:120]
    repository.commit()
    return success_response(serialize_conversation(item), "已更新諮詢")


@conversation_api_bp.delete("/<int:conversation_id>")
@login_required
def delete_conversation(conversation_id):
    repository = ConversationRepository()
    item = repository.get_for_user(conversation_id, g.current_user.id)
    if not item:
        return error_response("找不到諮詢紀錄", 404)
    item.deleted_at = utc_now()
    repository.commit()
    return "", 204


@conversation_api_bp.post("/<int:conversation_id>/messages")
@login_required
def create_message(conversation_id):
    content = str((request.get_json(silent=True) or {}).get("content", "")).strip()
    if not content:
        return error_response(
            "請輸入諮詢內容", 422, {"content": ["訊息內容不可為空"]}
        )
    try:
        assistant = ChatService().answer(
            g.current_user.id, conversation_id, content
        )
    except LookupError:
        return error_response("找不到諮詢紀錄", 404)
    except ValueError as exc:
        return error_response(str(exc), 422)
    return success_response(
        {"assistantMessage": serialize_message(assistant)},
        "已產生回覆",
        201,
    )
