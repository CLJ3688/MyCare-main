from datetime import date

from flask import Blueprint, g, request

from app.api.decorators import roles_required
from app.api.responses import error_response, success_response
from app.extensions import db
from app.models.entities import (
    AuditLog,
    Conversation,
    Feedback,
    KnowledgeArticle,
    KnowledgeVersion,
    Message,
    NavigationEvent,
    Topic,
    User,
)


admin_api_bp = Blueprint("admin_api", __name__, url_prefix="/api/v1/admin")


@admin_api_bp.get("/dashboard")
@roles_required("content_admin", "system_admin")
def dashboard():
    knowledge_count = db.session.scalar(
        db.select(db.func.count(KnowledgeArticle.id)).where(
            KnowledgeArticle.status == "published"
        )
    ) or 0
    data = {
        "userCount": db.session.scalar(db.select(db.func.count(User.id))) or 0,
        "conversationCount": db.session.scalar(
            db.select(db.func.count(Conversation.id)).where(
                Conversation.deleted_at.is_(None)
            )
        )
        or 0,
        "unansweredCount": db.session.scalar(
            db.select(db.func.count(Conversation.id)).where(
                Conversation.response_status.in_(("unanswered", "needs_review")),
                Conversation.deleted_at.is_(None),
            )
        )
        or 0,
        "navigationCount": db.session.scalar(
            db.select(db.func.count(NavigationEvent.id))
        )
        or 0,
        "feedbackCount": db.session.scalar(db.select(db.func.count(Feedback.id))) or 0,
        "knowledgeCount": knowledge_count,
    }
    return success_response(data, "已取得管理儀表板資料")


@admin_api_bp.get("/dashboard/details/<section>")
@roles_required("content_admin", "system_admin")
def dashboard_details(section):
    loaders = {
        "users": _user_details,
        "conversations": _conversation_details,
        "unanswered": _unanswered_details,
        "navigation": _navigation_details,
        "feedback": _feedback_details,
        "knowledge": _knowledge_details,
    }
    loader = loaders.get(section)
    if not loader:
        return error_response("不支援的明細類型", 404)
    return success_response(loader())


@admin_api_bp.get("/knowledge")
@roles_required("content_admin", "system_admin")
def list_knowledge():
    articles = db.session.scalars(
        db.select(KnowledgeArticle).order_by(
            KnowledgeArticle.status.desc(),
            KnowledgeArticle.updated_at.desc(),
        )
    ).unique()
    return success_response([_serialize_article(article) for article in articles])


@admin_api_bp.get("/knowledge/<int:article_id>")
@roles_required("content_admin", "system_admin")
def get_knowledge(article_id):
    article = db.session.get(KnowledgeArticle, article_id)
    if not article:
        return error_response("找不到知識庫資料", 404)
    return success_response(_serialize_article(article, include_content=True))


@admin_api_bp.post("/knowledge")
@roles_required("content_admin", "system_admin")
def create_knowledge():
    payload = request.get_json(silent=True) or {}
    parsed, error = _parse_knowledge_payload(payload)
    if error:
        return error

    topic = _get_or_create_topic(parsed["topic"], parsed["slug"])
    article = KnowledgeArticle(
        topic=topic,
        title=parsed["title"],
        status=parsed["status"],
    )
    article.versions.append(
        KnowledgeVersion(
            version_number=1,
            content=parsed["content"],
            source_name=parsed["sourceName"],
            source_url=parsed["sourceUrl"],
            issuing_authority=parsed["issuingAuthority"],
            effective_from=parsed["effectiveFrom"],
            effective_to=parsed.get("effectiveTo"),
        )
    )
    db.session.add(article)
    _write_audit("knowledge.create", "KnowledgeArticle", None)
    db.session.commit()
    return success_response(_serialize_article(article, include_content=True), "已新增知識庫資料", 201)


@admin_api_bp.patch("/knowledge/<int:article_id>")
@roles_required("content_admin", "system_admin")
def update_knowledge(article_id):
    article = db.session.get(KnowledgeArticle, article_id)
    if not article:
        return error_response("找不到知識庫資料", 404)

    payload = request.get_json(silent=True) or {}
    parsed, error = _parse_knowledge_payload(payload, partial=True)
    if error:
        return error

    if "topic" in parsed or "slug" in parsed:
        topic_name = parsed.get("topic", article.topic.name)
        slug = parsed.get("slug", article.topic.slug)
        article.topic = _get_or_create_topic(topic_name, slug)
    if "title" in parsed:
        article.title = parsed["title"]
    if "status" in parsed:
        article.status = parsed["status"]

    latest = _latest_version(article)
    version_fields = {
        "content",
        "sourceName",
        "sourceUrl",
        "issuingAuthority",
        "effectiveFrom",
        "effectiveTo",
    }
    if any(field in parsed for field in version_fields):
        next_number = (latest.version_number if latest else 0) + 1
        latest_values = {
            "content": latest.content if latest else "",
            "sourceName": latest.source_name if latest else "",
            "sourceUrl": latest.source_url if latest else "",
            "issuingAuthority": latest.issuing_authority if latest else "",
            "effectiveFrom": latest.effective_from if latest else date.today(),
            "effectiveTo": latest.effective_to if latest else None,
        }
        latest_values.update({key: parsed[key] for key in version_fields if key in parsed})
        article.versions.append(
            KnowledgeVersion(
                version_number=next_number,
                content=latest_values["content"],
                source_name=latest_values["sourceName"],
                source_url=latest_values["sourceUrl"],
                issuing_authority=latest_values["issuingAuthority"],
                effective_from=latest_values["effectiveFrom"],
                effective_to=latest_values["effectiveTo"],
            )
        )

    _write_audit("knowledge.update", "KnowledgeArticle", article.id)
    db.session.commit()
    return success_response(_serialize_article(article, include_content=True), "已更新知識庫資料")


def _user_details():
    users = db.session.scalars(
        db.select(User).order_by(User.created_at.desc()).limit(10)
    )
    return {
        "title": "最近使用者",
        "columns": ["姓名", "Email", "角色", "狀態", "建立時間"],
        "rows": [
            [user.display_name, user.email, user.role, user.status, user.created_at.isoformat()]
            for user in users
        ],
    }


def _conversation_details():
    conversations = db.session.scalars(
        db.select(Conversation)
        .where(Conversation.deleted_at.is_(None))
        .order_by(Conversation.updated_at.desc())
        .limit(10)
    )
    return {
        "title": "最近諮詢紀錄",
        "columns": ["標題", "狀態", "訊息數", "更新時間"],
        "rows": [
            [
                item.title,
                item.response_status,
                len(item.messages),
                item.updated_at.isoformat(),
            ]
            for item in conversations
        ],
    }


def _unanswered_details():
    conversations = db.session.scalars(
        db.select(Conversation)
        .where(
            Conversation.response_status.in_(("unanswered", "needs_review")),
            Conversation.deleted_at.is_(None),
        )
        .order_by(Conversation.updated_at.desc())
        .limit(10)
    )
    return {
        "title": "需人工確認問題",
        "columns": ["標題", "狀態", "最後訊息", "更新時間"],
        "rows": [
            [
                item.title,
                item.response_status,
                item.messages[-1].content[:80] if item.messages else "",
                item.updated_at.isoformat(),
            ]
            for item in conversations
        ],
    }


def _navigation_details():
    events = db.session.scalars(
        db.select(NavigationEvent).order_by(NavigationEvent.created_at.desc()).limit(10)
    )
    return {
        "title": "最近導覽事件",
        "columns": ["管道", "目標", "時間"],
        "rows": [[event.channel, event.target, event.created_at.isoformat()] for event in events],
    }


def _feedback_details():
    items = db.session.scalars(
        db.select(Feedback).order_by(Feedback.created_at.desc()).limit(10)
    )
    return {
        "title": "最近回饋",
        "columns": ["評分", "原因", "時間"],
        "rows": [[item.rating, item.reason or "", item.created_at.isoformat()] for item in items],
    }


def _knowledge_details():
    articles = db.session.scalars(
        db.select(KnowledgeArticle).order_by(KnowledgeArticle.updated_at.desc()).limit(10)
    ).unique()
    return {
        "title": "知識庫內容",
        "columns": ["主題", "標題", "狀態", "版本數"],
        "rows": [
            [article.topic.name, article.title, article.status, len(article.versions)]
            for article in articles
        ],
    }


def _serialize_article(article, include_content=False):
    latest = _latest_version(article)
    data = {
        "id": article.id,
        "title": article.title,
        "status": article.status,
        "topic": article.topic.name,
        "slug": article.topic.slug,
        "versions": len(article.versions),
        "updatedAt": article.updated_at.isoformat(),
        "latestVersion": latest.version_number if latest else None,
        "sourceName": latest.source_name if latest else "",
        "sourceUrl": latest.source_url if latest else "",
        "issuingAuthority": latest.issuing_authority if latest else "",
        "effectiveFrom": latest.effective_from.isoformat() if latest else "",
        "effectiveTo": latest.effective_to.isoformat() if latest and latest.effective_to else "",
    }
    if include_content:
        data["content"] = latest.content if latest else ""
        data["versionHistory"] = [
            {
                "versionNumber": version.version_number,
                "sourceName": version.source_name,
                "effectiveFrom": version.effective_from.isoformat(),
                "effectiveTo": version.effective_to.isoformat() if version.effective_to else "",
                "publishedAt": version.published_at.isoformat(),
            }
            for version in sorted(article.versions, key=lambda item: item.version_number, reverse=True)
        ]
    return data


def _parse_knowledge_payload(payload, partial=False):
    required = [
        "topic",
        "slug",
        "title",
        "content",
        "sourceName",
        "sourceUrl",
        "issuingAuthority",
        "effectiveFrom",
    ]
    errors = {}
    for key in required:
        if not partial and not str(payload.get(key, "")).strip():
            errors[key] = ["此欄位必填"]
    if errors:
        return None, error_response("請檢查知識庫欄位", 422, errors)

    parsed = {}
    text_keys = [
        "topic",
        "slug",
        "title",
        "content",
        "sourceName",
        "sourceUrl",
        "issuingAuthority",
    ]
    for key in text_keys:
        if key in payload:
            value = str(payload.get(key, "")).strip()
            if value or not partial:
                parsed[key] = value

    status = str(payload.get("status", "published")).strip() or "published"
    if "status" in payload or not partial:
        if status not in {"draft", "published", "archived"}:
            return None, error_response("狀態必須是 draft、published 或 archived", 422)
        parsed["status"] = status

    for key in ("effectiveFrom", "effectiveTo"):
        if key not in payload:
            continue
        value = str(payload.get(key, "")).strip()
        if not value:
            parsed[key] = None
            continue
        try:
            parsed[key] = date.fromisoformat(value)
        except ValueError:
            return None, error_response("日期格式必須是 YYYY-MM-DD", 422, {key: ["日期格式錯誤"]})
    return parsed, None


def _get_or_create_topic(name, slug):
    topic = db.session.scalar(db.select(Topic).where(Topic.slug == slug))
    if topic:
        topic.name = name
        topic.is_active = True
        return topic
    topic = Topic(name=name, slug=slug)
    db.session.add(topic)
    db.session.flush()
    return topic


def _latest_version(article):
    if not article.versions:
        return None
    return max(article.versions, key=lambda item: item.version_number)


def _write_audit(action, resource_type, resource_id):
    db.session.add(
        AuditLog(
            actor_user_id=g.current_user.id,
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id) if resource_id else None,
        )
    )
