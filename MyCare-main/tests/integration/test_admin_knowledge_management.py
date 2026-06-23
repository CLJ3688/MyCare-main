from app.extensions import db
from app.models.entities import User


def create_admin(client, app):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "knowledge-admin@example.com",
            "password": "StrongPass123!",
            "displayName": "知識管理者",
        },
    )
    with app.app_context():
        user = db.session.scalar(
            db.select(User).where(User.email == "knowledge-admin@example.com")
        )
        user.role = "system_admin"
        db.session.commit()
    client.post(
        "/api/v1/auth/login",
        json={"email": "knowledge-admin@example.com", "password": "StrongPass123!"},
    )


def test_admin_can_view_dashboard_details_and_update_knowledge(client, app):
    create_admin(client, app)

    created = client.post(
        "/api/v1/admin/knowledge",
        json={
            "topic": "送餐服務",
            "slug": "meal-delivery",
            "title": "送餐服務說明",
            "content": "送餐服務可協助有營養餐飲需求的長照個案取得餐食資源。",
            "sourceName": "測試來源",
            "sourceUrl": "https://1966.gov.tw/",
            "issuingAuthority": "衛生福利部",
            "effectiveFrom": "2026-01-01",
        },
    )
    assert created.status_code == 201
    article_id = created.get_json()["data"]["id"]

    detail = client.get("/api/v1/admin/dashboard/details/knowledge")
    assert detail.status_code == 200
    assert detail.get_json()["data"]["rows"]

    item = client.get(f"/api/v1/admin/knowledge/{article_id}")
    assert item.status_code == 200
    assert item.get_json()["data"]["content"].startswith("送餐服務")

    updated = client.patch(
        f"/api/v1/admin/knowledge/{article_id}",
        json={
            "topic": "送餐服務",
            "slug": "meal-delivery",
            "title": "送餐服務與營養餐飲",
            "content": "更新後的送餐服務內容。",
            "sourceName": "更新來源",
            "sourceUrl": "https://1966.gov.tw/",
            "issuingAuthority": "衛生福利部",
            "effectiveFrom": "2026-02-01",
            "status": "draft",
        },
    )
    assert updated.status_code == 200
    data = updated.get_json()["data"]
    assert data["title"] == "送餐服務與營養餐飲"
    assert data["status"] == "draft"
    assert data["latestVersion"] == 2
