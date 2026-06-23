from app.extensions import db
from app.models.entities import Conversation, Message, MessageCitation


class ConversationRepository:
    def create(self, user_id, title="新的諮詢"):
        conversation = Conversation(user_id=user_id, title=title)
        db.session.add(conversation)
        db.session.commit()
        return conversation

    def list_for_user(self, user_id):
        statement = (
            db.select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.deleted_at.is_(None),
            )
            .order_by(Conversation.updated_at.desc())
        )
        return list(db.session.scalars(statement))

    def get_for_user(self, conversation_id, user_id):
        return db.session.scalar(
            db.select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
                Conversation.deleted_at.is_(None),
            )
        )

    def add_message(self, conversation, role, content, status, model_name=None):
        message = Message(
            conversation=conversation,
            role=role,
            content=content,
            status=status,
            model_name=model_name,
        )
        db.session.add(message)
        db.session.flush()
        return message

    def add_citation(self, message, version):
        db.session.add(
            MessageCitation(
                message=message,
                knowledge_version_id=version.id,
                source_url=version.source_url,
                source_title=version.source_name,
            )
        )

    def commit(self):
        db.session.commit()
