from app.extensions import db
from app.models.entities import User


def create_admin(client, app):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "admin@example.com",
            "password": "StrongPass123!",
            "displayName": "管理者",
        },
    )
    with app.app_context():
        user = db.session.scalar(
            db.select(User).where(User.email == "admin@example.com")
        )
        user.role = "system_admin"
        db.session.commit()
    client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongPass123!"},
    )


def test_security_headers_are_present(client):
    response = client.get("/")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert "'unsafe-eval'" not in response.headers["Content-Security-Policy"]


def test_csp_supports_the_local_vue_template_compiler(client):
    response = client.get("/register")

    assert "'unsafe-eval'" in response.headers["Content-Security-Policy"]


def test_admin_can_list_and_create_knowledge(client, app):
    create_admin(client, app)

    created = client.post(
        "/api/v1/admin/knowledge",
        json={
            "topic": "喘息服務",
            "slug": "respite",
            "title": "喘息服務資訊",
            "content": "喘息服務資訊應由照管中心依正式評估提供。",
            "sourceName": "衛福部長照專區",
            "sourceUrl": "https://1966.gov.tw/",
            "issuingAuthority": "衛生福利部",
            "effectiveFrom": "2026-01-01",
        },
    )
    assert created.status_code == 201

    response = client.get("/api/v1/admin/knowledge")
    assert response.status_code == 200
    assert any(item["title"] == "喘息服務資訊" for item in response.get_json()["data"])
