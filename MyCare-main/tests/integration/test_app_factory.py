import pytest
from flask import Flask

from app import create_app


def test_create_app_returns_testing_application():
    app = create_app("testing")

    assert isinstance(app, Flask)
    assert app.config["TESTING"] is True
    assert app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite:")


def test_health_endpoint_returns_standard_envelope(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "data": {"status": "healthy", "service": "MyCare"},
        "message": "服務正常",
    }


def test_production_rejects_default_secret_key(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app("production")
