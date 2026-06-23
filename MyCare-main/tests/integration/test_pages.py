def test_home_page_contains_brand_and_primary_action(client):
    response = client.get("/")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "MyCare" in html
    assert "長照 3.0" in html
    assert "開始諮詢" in html


def test_chat_page_redirects_anonymous_user(client):
    response = client.get("/chat")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_chat_page_uses_viewport_shell_without_site_footer(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "chat@example.com",
            "password": "StrongPass123!",
            "displayName": "聊天測試者",
        },
    )
    client.post(
        "/api/v1/auth/login",
        json={"email": "chat@example.com", "password": "StrongPass123!"},
    )

    response = client.get("/chat")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'class="chat-page"' in html
    assert 'class="site-footer"' not in html
    assert 'class="chat-composer-wrap"' in html


def test_chat_page_places_user_avatar_after_message_bubble(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "chat-layout@example.com",
            "password": "StrongPass123!",
            "displayName": "聊天版面測試",
        },
    )
    client.post(
        "/api/v1/auth/login",
        json={"email": "chat-layout@example.com", "password": "StrongPass123!"},
    )

    response = client.get("/chat")
    html = response.get_data(as_text=True)

    bubble_position = html.index('<div class="message-bubble">')
    user_avatar_position = html.index(
        '<div v-if="message.role === \'user\'" class="message-avatar"'
    )

    assert response.status_code == 200
    assert bubble_position < user_avatar_position


def test_login_and_register_pages_render(client):
    assert client.get("/login").status_code == 200
    response = client.get("/register")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert 'id="confirmPassword"' in html
    assert 'id="privacyConsent"' in html


def test_admin_page_rejects_regular_user(client):
    client.post(
        "/api/v1/auth/register",
        json={
            "email": "user@example.com",
            "password": "StrongPass123!",
            "displayName": "一般使用者",
        },
    )
    client.post(
        "/api/v1/auth/login",
        json={"email": "user@example.com", "password": "StrongPass123!"},
    )

    response = client.get("/admin")
    assert response.status_code == 403
