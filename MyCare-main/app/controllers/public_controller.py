from flask import Blueprint, g, redirect, render_template, session, url_for

from app.repositories.user_repository import UserRepository


public_bp = Blueprint("public", __name__)


@public_bp.before_app_request
def load_current_user():
    user_id = session.get("user_id")
    g.current_user = UserRepository().get_by_id(user_id) if user_id else None


@public_bp.get("/")
def home():
    return render_template("pages/home.html")


@public_bp.get("/about")
def about():
    return render_template("pages/about.html")


@public_bp.get("/privacy")
def privacy():
    return render_template("pages/legal.html", page="privacy")


@public_bp.get("/terms")
def terms():
    return render_template("pages/legal.html", page="terms")


@public_bp.get("/login")
def login_page():
    if g.current_user:
        return redirect(url_for("public.chat"))
    return render_template("pages/auth.html", mode="login")


@public_bp.get("/register")
def register_page():
    if g.current_user:
        return redirect(url_for("public.chat"))
    return render_template("pages/auth.html", mode="register")


@public_bp.get("/forgot-password")
def forgot_password_page():
    return render_template("pages/forgot_password.html")


@public_bp.get("/chat")
@public_bp.get("/chat/<int:conversation_id>")
def chat(conversation_id=None):
    if not g.current_user:
        return redirect(url_for("public.login_page", next="/chat"))
    return render_template(
        "pages/chat.html",
        conversation_id=conversation_id,
    )


@public_bp.get("/profile")
def profile():
    if not g.current_user:
        return redirect(url_for("public.login_page"))
    return render_template("pages/profile.html")


@public_bp.get("/admin")
@public_bp.get("/admin/knowledge")
@public_bp.get("/admin/conversations")
@public_bp.get("/admin/audit-logs")
def admin():
    if not g.current_user:
        return redirect(url_for("public.login_page"))
    if g.current_user.role not in {"content_admin", "system_admin"}:
        return render_template(
            "errors/error.html",
            status_code=403,
            title="沒有權限",
            message="此頁面僅限管理員使用，請確認登入帳號的角色權限。",
        ), 403
    return render_template("pages/admin.html")
