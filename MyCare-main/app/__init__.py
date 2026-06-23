import logging
import os
import click
from pathlib import Path
from getpass import getpass

from flask import Flask, request

from app.api.responses import success_response
from app.config import CONFIGS
from app.errors.handlers import register_error_handlers
from app.extensions import csrf, db


def create_app(config_name=None, test_config=None):
    name = config_name or os.getenv("FLASK_CONFIG", "development")
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(CONFIGS.get(name, CONFIGS["development"]))
    if test_config:
        app.config.update(test_config)
    if name == "production" and app.config["SECRET_KEY"] == "dev-only-change-me":
        raise RuntimeError("Production requires a SECRET_KEY environment variable.")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401
    from app.api.admin_api_controller import admin_api_bp
    from app.api.auth_api_controller import auth_api_bp
    from app.api.conversation_api_controller import conversation_api_bp
    from app.api.engagement_api_controller import engagement_api_bp
    from app.api.profile_api_controller import profile_api_bp
    from app.controllers.public_controller import public_bp

    app.register_blueprint(auth_api_bp)
    app.register_blueprint(profile_api_bp)
    app.register_blueprint(conversation_api_bp)
    app.register_blueprint(admin_api_bp)
    app.register_blueprint(engagement_api_bp)
    app.register_blueprint(public_bp)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    @app.get("/health")
    def health():
        return success_response(
            {"status": "healthy", "service": "MyCare"},
            "服務正常",
        )

    @app.after_request
    def add_security_headers(response):
        uses_vue_template_compiler = request.path in {
            "/login",
            "/register",
            "/profile",
            "/admin",
            "/admin/knowledge",
            "/admin/conversations",
            "/admin/audit-logs",
        } or request.path.startswith("/chat")
        script_policy = (
            "script-src 'self' 'unsafe-eval'"
            if uses_vue_template_compiler
            else "script-src 'self'"
        )
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            # The no-build Vue global distribution compiles in-DOM templates.
            # Replace this with the runtime-only build and precompiled templates
            # before removing unsafe-eval.
            f"default-src 'self'; {script_policy}; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
            "base-uri 'self'; form-action 'self'",
        )
        return response

    @app.cli.command("init-db")
    def init_db_command():
        from app.services.knowledge_service import seed_default_knowledge

        db.create_all()
        seed_default_knowledge()
        click.echo("SQLite database initialized.")

    @app.cli.command("create-admin")
    @click.argument("email")
    def create_admin_command(email):
        from app.repositories.user_repository import UserRepository

        repository = UserRepository()
        user = repository.get_by_email(email)
        if not user:
            password = getpass("Password: ")
            user = repository.create(email, password, "系統管理者")
        user.role = "system_admin"
        repository.save(user)
        click.echo(f"Administrator ready: {user.email}")

    if not app.config["TESTING"]:
        with app.app_context():
            from app.services.knowledge_service import seed_default_knowledge

            db.create_all()
            seed_default_knowledge()

    register_error_handlers(app)
    return app
