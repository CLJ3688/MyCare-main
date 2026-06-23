from datetime import date

from app.extensions import db
from app.models.entities import KnowledgeArticle, KnowledgeVersion, Topic


class KnowledgeRepository:
    def list_current(self):
        today = date.today()
        statement = (
            db.select(KnowledgeVersion)
            .join(KnowledgeArticle)
            .where(
                KnowledgeArticle.status == "published",
                KnowledgeVersion.effective_from <= today,
                db.or_(
                    KnowledgeVersion.effective_to.is_(None),
                    KnowledgeVersion.effective_to >= today,
                ),
            )
            .order_by(KnowledgeVersion.published_at.desc())
        )
        return list(db.session.scalars(statement).unique())

    def find_topic(self, slug):
        return db.session.scalar(db.select(Topic).where(Topic.slug == slug))

    def add(self, instance):
        db.session.add(instance)

    def commit(self):
        db.session.commit()

