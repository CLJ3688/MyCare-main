def test_unknown_api_route_uses_safe_error_envelope(client):
    response = client.get("/api/v1/not-found")

    assert response.status_code == 404
    assert response.get_json() == {
        "success": False,
        "data": None,
        "message": "找不到指定資源",
    }


def test_unknown_page_renders_error_page(client):
    response = client.get("/not-found")

    assert response.status_code == 404
    assert "找不到頁面" in response.get_data(as_text=True)

