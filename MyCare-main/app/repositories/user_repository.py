from app.extensions import db
from app.models.entities import User


class UserRepository:
    def get_by_email(self, email):
        return db.session.scalar(db.select(User).where(User.email == email.lower()))

    def get_by_id(self, user_id):
        return db.session.get(User, user_id)

    def create(self, email, password, display_name, phone=None):
        user = User(
            email=email.lower(),
            display_name=display_name.strip(),
            phone=phone or None,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        return user

    def save(self, user):
        db.session.add(user)
        db.session.commit()
        return user

