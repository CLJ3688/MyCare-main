from datetime import date, datetime, timezone

from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utc_now():
    return datetime.now(timezone.utc)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = db.Column(
        db.DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class User(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    phone = db.Column(db.String(30))
    role = db.Column(db.String(30), default="user", nullable=False)
    status = db.Column(db.String(30), default="active", nullable=False)
    deleted_at = db.Column(db.DateTime(timezone=True))

    conversations = db.relationship(
        "Conversation", back_populates="user", cascade="all, delete-orphan"
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Topic(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)


class KnowledgeArticle(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    status = db.Column(db.String(30), default="draft", nullable=False)
    versions = db.relationship(
        "KnowledgeVersion", back_populates="article", cascade="all, delete-orphan"
    )
    topic = db.relationship("Topic")


class KnowledgeVersion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    article_id = db.Column(
        db.Integer, db.ForeignKey("knowledge_article.id"), nullable=False
    )
    version_number = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    source_name = db.Column(db.String(200), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    issuing_authority = db.Column(db.String(150), nullable=False)
    effective_from = db.Column(db.Date, nullable=False, default=date.today)
    effective_to = db.Column(db.Date)
    verified_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    published_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    article = db.relationship("KnowledgeArticle", back_populates="versions")


class Conversation(TimestampMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(120), default="新的諮詢", nullable=False)
    primary_topic_id = db.Column(db.Integer, db.ForeignKey("topic.id"))
    response_status = db.Column(db.String(30), default="unanswered", nullable=False)
    deleted_at = db.Column(db.DateTime(timezone=True))
    user = db.relationship("User", back_populates="conversations")
    messages = db.relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(
        db.Integer, db.ForeignKey("conversation.id"), nullable=False, index=True
    )
    role = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(30), default="answered", nullable=False)
    model_name = db.Column(db.String(100))
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    conversation = db.relationship("Conversation", back_populates="messages")
    citations = db.relationship(
        "MessageCitation", cascade="all, delete-orphan", back_populates="message"
    )


class MessageCitation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey("message.id"), nullable=False)
    knowledge_version_id = db.Column(
        db.Integer, db.ForeignKey("knowledge_version.id"), nullable=False
    )
    source_url = db.Column(db.String(500), nullable=False)
    source_title = db.Column(db.String(200), nullable=False)
    retrieved_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
    message = db.relationship("Message", back_populates="citations")


class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, db.ForeignKey("message.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    rating = db.Column(db.String(30), nullable=False)
    reason = db.Column(db.String(500))
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)


class NavigationEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    conversation_id = db.Column(db.Integer, db.ForeignKey("conversation.id"))
    channel = db.Column(db.String(40), nullable=False)
    target = db.Column(db.String(300), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)


class AuditLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    action = db.Column(db.String(100), nullable=False)
    resource_type = db.Column(db.String(100), nullable=False)
    resource_id = db.Column(db.String(100))
    metadata_json = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), default=utc_now, nullable=False)
