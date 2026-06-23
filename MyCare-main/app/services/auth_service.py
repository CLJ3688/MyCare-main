import re

from app.repositories.user_repository import UserRepository


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ValidationError(Exception):
    def __init__(self, errors):
        super().__init__("輸入資料有誤")
        self.errors = errors


class ConflictError(Exception):
    pass


class AuthenticationError(Exception):
    pass


class AuthService:
    def __init__(self, repository=None):
        self.repository = repository or UserRepository()

    def register(self, payload):
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))
        display_name = str(payload.get("displayName", "")).strip()
        errors = {}
        if not EMAIL_PATTERN.match(email):
            errors["email"] = ["請輸入有效的電子郵件"]
        if len(password) < 10 or not any(c.isdigit() for c in password):
            errors["password"] = ["密碼至少 10 字元且需包含數字"]
        if not display_name:
            errors["displayName"] = ["請輸入姓名或暱稱"]
        if errors:
            raise ValidationError(errors)
        if self.repository.get_by_email(email):
            raise ConflictError("此電子郵件已註冊")
        return self.repository.create(
            email, password, display_name, payload.get("phone")
        )

    def authenticate(self, payload):
        email = str(payload.get("email", "")).strip().lower()
        password = str(payload.get("password", ""))
        user = self.repository.get_by_email(email)
        if not user or user.status != "active" or not user.check_password(password):
            raise AuthenticationError("電子郵件或密碼錯誤")
        return user

    def change_password(self, user, payload):
        current_password = str(payload.get("currentPassword", ""))
        new_password = str(payload.get("newPassword", ""))
        confirm_password = str(payload.get("confirmPassword", ""))
        errors = {}

        if not current_password:
            errors["currentPassword"] = ["請輸入目前密碼"]
        if len(new_password) < 10 or not any(c.isdigit() for c in new_password):
            errors["newPassword"] = ["新密碼至少需要 10 個字元，且包含數字"]
        if new_password != confirm_password:
            errors["confirmPassword"] = ["兩次輸入的新密碼不一致"]
        if errors:
            raise ValidationError(errors)

        if not user.check_password(current_password):
            raise AuthenticationError("目前密碼不正確")
        if user.check_password(new_password):
            raise ValidationError({"newPassword": ["新密碼不可與目前密碼相同"]})

        user.set_password(new_password)
        return self.repository.save(user)


def serialize_user(user):
    return {
        "id": user.id,
        "email": user.email,
        "displayName": user.display_name,
        "phone": user.phone,
        "role": user.role,
    }
