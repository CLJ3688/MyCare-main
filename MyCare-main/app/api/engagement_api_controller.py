from flask import Blueprint, g, request

from app.api.decorators import login_required
from app.api.responses import error_response, success_response
from app.extensions import db
from app.models.entities import Feedback, Message, NavigationEvent
from app.repositories.conversation_repository import ConversationRepository


engagement_api_bp = Blueprint(
    "engagement_api", __name__, url_prefix="/api/v1"
)


@engagement_api_bp.post("/messages/<int:message_id>/feedback")
@login_required
def create_feedback(message_id):
    message = db.session.get(Message, message_id)
    if (
        not message
        or not ConversationRepository().get_for_user(
            message.conversation_id, g.current_user.id
        )
    ):
        return error_response("找不到指定資源", 404)
    payload = request.get_json(silent=True) or {}
    rating = payload.get("rating")
    if rating not in {"helpful", "not_helpful", "report"}:
        return error_response(
            "輸入資料有誤",
            422,
            {"rating": ["請選擇有效的回饋類型"]},
        )
    feedback = Feedback(
        message_id=message_id,
        user_id=g.current_user.id,
        rating=rating,
        reason=str(payload.get("reason", ""))[:500] or None,
    )
    db.session.add(feedback)
    db.session.commit()
    return success_response({"id": feedback.id}, "感謝你的回饋", 201)


@engagement_api_bp.post("/navigation-events")
@login_required
def create_navigation_event():
    payload = request.get_json(silent=True) or {}
    channel = str(payload.get("channel", "")).strip()
    target = str(payload.get("target", "")).strip()
    if channel not in {"phone", "official_link", "local_center"} or not target:
        return error_response("輸入資料有誤", 422)
    event = NavigationEvent(
        user_id=g.current_user.id,
        conversation_id=payload.get("conversationId"),
        channel=channel,
        target=target[:300],
    )
    db.session.add(event)
    db.session.commit()
    return success_response({"id": event.id}, "操作已記錄", 201)

