from app.extensions import db
from app.models.entities import User
from app.repositories.conversation_repository import ConversationRepository
from app.repositories.knowledge_repository import KnowledgeRepository
from app.repositories.user_repository import UserRepository
from app.services.chat_service import ChatService
from app.services.knowledge_service import seed_default_knowledge


def register(client, email="user@example.com", password="StrongPass123!"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "displayName": "測試使用者",
            "phone": "0912345678",
        },
    )


def login(client, email="user@example.com", password="StrongPass123!"):
    return client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )


def test_registration_login_and_profile_flow(client):
    response = register(client)
    assert response.status_code == 201
    assert response.get_json()["data"]["email"] == "user@example.com"

    duplicate = register(client)
    assert duplicate.status_code == 409

    response = login(client)
    assert response.status_code == 200

    profile = client.get("/api/v1/profile")
    assert profile.status_code == 200
    assert profile.get_json()["data"]["displayName"] == "測試使用者"
    assert "passwordHash" not in profile.get_data(as_text=True)


def test_authenticated_user_can_change_password(client):
    register(client)
    login(client)

    response = client.patch(
        "/api/v1/profile/password",
        json={
            "currentPassword": "StrongPass123!",
            "newPassword": "NewStrongPass456!",
            "confirmPassword": "NewStrongPass456!",
        },
    )

    assert response.status_code == 200
    assert response.get_json()["success"] is True

    client.post("/api/v1/auth/logout")
    old_login = login(client)
    assert old_login.status_code == 401

    new_login = login(client, password="NewStrongPass456!")
    assert new_login.status_code == 200


def test_change_password_requires_valid_current_password(client):
    register(client)
    login(client)

    response = client.patch(
        "/api/v1/profile/password",
        json={
            "currentPassword": "WrongPass123!",
            "newPassword": "NewStrongPass456!",
            "confirmPassword": "NewStrongPass456!",
        },
    )

    assert response.status_code == 400
    assert response.get_json()["success"] is False


def test_change_password_validates_new_password(client):
    register(client)
    login(client)

    weak_response = client.patch(
        "/api/v1/profile/password",
        json={
            "currentPassword": "StrongPass123!",
            "newPassword": "short",
            "confirmPassword": "short",
        },
    )
    mismatch_response = client.patch(
        "/api/v1/profile/password",
        json={
            "currentPassword": "StrongPass123!",
            "newPassword": "NewStrongPass456!",
            "confirmPassword": "AnotherStrongPass789!",
        },
    )

    assert weak_response.status_code == 422
    assert "newPassword" in weak_response.get_json()["errors"]
    assert mismatch_response.status_code == 422
    assert "confirmPassword" in mismatch_response.get_json()["errors"]


def test_invalid_registration_returns_field_errors(client):
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "bad", "password": "short", "displayName": ""},
    )

    assert response.status_code == 422
    assert set(response.get_json()["errors"]) == {
        "email",
        "password",
        "displayName",
    }


def test_chat_answer_has_citations_and_navigation(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation = client.post("/api/v1/conversations", json={})
    conversation_id = conversation.get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "1966 長照服務要怎麼申請？"},
    )

    assert response.status_code == 201
    data = response.get_json()["data"]
    assert data["assistantMessage"]["citations"]
    assert data["assistantMessage"]["nextSteps"]
    content = data["assistantMessage"]["content"]
    assert "1966" in content
    assert "長照服務申請方式" in content
    assert "申請後流程" in content
    assert "提醒" in content
    assert "關鍵詞：" not in content


def test_chat_refuses_unsupported_policy_claim(client):
    register(client)
    login(client)
    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "請保證我一定可以通過並拿到最高補助額度"},
    )

    assert response.status_code == 201
    message = response.get_json()["data"]["assistantMessage"]
    assert "無法替代正式資格認定" in message["content"]
    assert message["status"] == "needs_review"


def test_chat_benefit_amount_question_returns_level_list(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "每個失能等級能補助多少？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "照顧及專業服務每月給付額度" in content
    assert "1. 第 2 級：10,020 元。" in content
    assert "7. 第 8 級：36,180 元。" in content
    assert "其他常見給付" in content
    assert "經評估為長照需要等級" not in content
    assert "關鍵詞：" not in content


def test_chat_application_documents_question_returns_document_checklist(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "申請長照要準備的資料？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "申請長照建議先準備資料" in content
    assert "被照顧者身分證明資料" in content
    assert "身心障礙證明或手冊" in content
    assert "未明列全國一致的完整應備文件清單" in content
    assert "長照服務申請資格與流程" not in content
    assert "關鍵詞：" not in content


def test_chat_disability_level_standard_explains_official_assessment_limits(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "失能分級標準為何？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "長照失能等級怎麼判定" in content
    assert "照顧管理評估量表" in content
    assert "目前無法提供自行判級" in content
    assert "請撥打 1966" in content
    assert "照顧及專業服務每月給付額度" not in content
    assert "關鍵詞：" not in content


def test_chat_assistive_benefit_question_returns_structured_answer(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "購買輔具有補助嗎？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "輔具補助" in content
    assert "輔具購買" in content
    assert "每 3 年額度第一組 40,000 元、第二組 60,000 元" in content
    assert "智慧科技輔具" in content
    assert "居家無障礙改善補助" not in content
    assert "輔具服務與居家無障礙環境改善可協助失能者取得" not in content
    assert "關鍵詞：" not in content


def test_chat_specific_assistive_item_benefit_question_returns_structured_answer(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "購買輪椅有補助嗎？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "輔具補助" in content
    assert "輪椅" in content
    assert "居家無障礙改善補助" not in content
    assert "我找到相關官方資料主題" not in content


def test_chat_home_accessibility_benefit_question_returns_separated_answer(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "居家無障礙空間補助多少？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "居家無障礙改善補助" in content
    assert "扶手、門檻改善、居家環境安全調整" in content
    assert "第一組 40,000 元、第二組 60,000 元" in content
    assert "輔具租借" not in content


def test_chat_service_catalog_question_returns_keyword_answer(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "家人行動不便，可以申請哪些長照服務？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "依關鍵字判斷" not in content
    assert "可申請服務" in content
    assert "1. 居家服務" in content
    assert "2. 交通接送" in content
    assert "3. 輔具服務" in content
    assert "關鍵詞：" not in content


def test_chat_specific_service_question_returns_service_details(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "居家服務有哪些？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "居家服務細項" in content
    assert "基本身體清潔" in content
    assert "陪同外出或就醫" in content
    assert "關鍵詞：" not in content


def test_chat_answers_small_multifunction_from_knowledge(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "什麼是小規模多機能？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "小規模多機能" in content
    assert "臨時夜間住宿" in content
    assert "只能回答" not in content


def test_chat_says_when_specific_application_detail_is_not_in_knowledge(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "喘息服務如何申請？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "沒有找到「喘息服務」單獨申請流程" in content
    assert "撥打 1966" in content
    assert "關鍵詞：" not in content


def test_chat_policy_difference_uses_summary_not_source_copy(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "長照 3.0 和原本服務有什麼差異？"},
    )

    assert response.status_code == 201
    content = response.get_json()["data"]["assistantMessage"]["content"]
    assert "長照 3.0 與原本服務的主要差異" in content
    assert "不是把原本服務推翻" in content
    assert "回答長照 3.0 政策問題時" not in content
    assert "衛福部長照專區公告《長照十年計畫" not in content
    assert "關鍵詞：" not in content


def test_chat_city_institution_query_lists_five_basic_fields(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "高雄市配合長照的機構有哪些？"},
    )

    assert response.status_code == 201
    message = response.get_json()["data"]["assistantMessage"]
    content = message["content"]
    assert "高雄市長照機構資料" in content
    assert content.count("機構地址：") == 5
    assert content.count("連絡電話：") == 5
    assert "電子郵件" not in content
    assert "衛生福利部旗山醫院居家式服務類長期照顧服務機構" in content
    assert "關鍵詞：" not in content


def test_chat_non_six_municipality_institution_query_links_official_map(client, app):
    register(client)
    login(client)
    with app.app_context():
        seed_default_knowledge()

    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]

    response = client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"content": "南投縣長照機構有哪些？"},
    )

    assert response.status_code == 201
    message = response.get_json()["data"]["assistantMessage"]
    content = message["content"]
    assert "南投縣機構查詢" in content
    assert "https://ltcpap.mohw.gov.tw/public/index.html" in content
    assert any(step["label"] == "開啟長照服務資源地圖" for step in message["nextSteps"])


def test_chat_sends_selected_knowledge_to_ollama(app):
    class FakeOllamaClient:
        def __init__(self):
            self.messages = None

        def chat(self, messages):
            self.messages = messages
            return (
                "關鍵詞:照顧服務,喘息,輔具\n"
                "依知識庫，長照服務包含照顧服務、專業服務、喘息、輔具與居家無障礙、"
                "交通接送及餐食相關資源。\n\n提醒：MyCare 提供中華民國 116 年長照 3.0 資訊導引。"
            )

    with app.app_context():
        app.config["CHAT_PROVIDER"] = "ollama"
        seed_default_knowledge()
        user = UserRepository().create(
            "knowledge-chat@example.com",
            "StrongPass123!",
            "知識庫測試者",
        )
        conversation = ConversationRepository().create(user.id)
        fake_client = FakeOllamaClient()

        assistant = ChatService(ollama_client=fake_client).answer(
            user.id,
            conversation.id,
            "請說明長照輔具、送餐與照顧服務的安排重點",
        )

        system_content = fake_client.messages[0]["content"]
        assert "知識庫資料" in system_content
        assert "照顧服務內容" in system_content
        assert "輔具服務與居家無障礙環境改善" in system_content
        assert "餐食照顧、營養照護與送餐諮詢" in system_content
        assert "關鍵詞:" not in system_content
        assert "關鍵詞：" not in system_content
        assert "關鍵詞:" not in assistant.content
        assert "關鍵詞：" not in assistant.content
        assert assistant.citations
        assert assistant.model_name == "gemma4:31b-cloud"


def test_chat_sanitizes_markdown_bullets_from_ollama(app):
    class FakeOllamaClient:
        def chat(self, messages):
            return (
                "您好，關於 1966 長照服務的申請方式，為您整理如下：\n\n"
                "**申請管道:**\n\n"
                "* 撥打 1966 長照服務專線。\n"
                "* 洽詢所在地長期照顧管理中心。\n"
                "* 透過衛福部線上申請系統辦理。\n\n"
                "**後續流程:**\n\n"
                "申請後會由照管中心安排評估。\n\n"
                "提醒：MyCare 提供中華民國 116 年長照 3.0 資訊導引。"
            )

    with app.app_context():
        app.config["CHAT_PROVIDER"] = "ollama"
        seed_default_knowledge()
        user = UserRepository().create(
            "markdown-chat@example.com",
            "StrongPass123!",
            "Markdown 測試者",
        )
        conversation = ConversationRepository().create(user.id)

        assistant = ChatService(ollama_client=FakeOllamaClient()).answer(
            user.id,
            conversation.id,
            "1966 長照服務要怎麼申請？",
        )

        assert "**" not in assistant.content
        assert "\n*" not in assistant.content
        assert "申請管道" in assistant.content
        assert "1. 撥打 1966 長照服務專線。" in assistant.content
        assert "2. 洽詢所在地長期照顧管理中心。" in assistant.content
        assert "3. 透過衛福部線上申請系統辦理。" in assistant.content
        assert "後續流程" in assistant.content


def test_seeded_knowledge_covers_required_long_term_care_topics(app):
    with app.app_context():
        seed_default_knowledge()
        versions = KnowledgeRepository().list_current()
        contents = "\n".join(version.content for version in versions)
        slugs = {version.article.topic.slug for version in versions}

        assert "policy-115-approved" in slugs
        assert "care-services" in slugs
        assert "respite-services" in slugs
        assert "assistive-home-accessibility" in slugs
        assert "benefit-levels" in slugs
        assert "meal-nutrition-services" in slugs
        assert "長照十年計畫 3.0（115-124 年）核定本" in contents
        assert "照顧及專業服務每月額度" in contents
        assert "送餐" in contents


def test_user_cannot_read_another_users_conversation(client, app):
    register(client, "owner@example.com")
    login(client, "owner@example.com")
    conversation_id = client.post(
        "/api/v1/conversations", json={}
    ).get_json()["data"]["id"]
    client.post("/api/v1/auth/logout")

    register(client, "other@example.com")
    login(client, "other@example.com")
    response = client.get(f"/api/v1/conversations/{conversation_id}")

    assert response.status_code == 404


def test_admin_dashboard_requires_admin_role(client, app):
    register(client)
    login(client)
    assert client.get("/api/v1/admin/dashboard").status_code == 403

    with app.app_context():
        user = db.session.scalar(
            db.select(User).where(User.email == "user@example.com")
        )
        user.role = "system_admin"
        db.session.commit()

    response = client.get("/api/v1/admin/dashboard")
    assert response.status_code == 200
    assert "conversationCount" in response.get_json()["data"]
