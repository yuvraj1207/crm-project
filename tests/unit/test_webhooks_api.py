import json

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.db.database import get_db
from app.integrations.woocommerce.signature import compute_signature
from app.main import app


@pytest.fixture()
def api_client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_root_serves_frontend_and_static_assets(api_client):
    home = api_client.get("/")
    assert home.status_code == 200
    assert "text/html" in home.headers["content-type"]
    assert "WooCommerce CRM" in home.text

    assert api_client.get("/static/styles.css").status_code == 200
    assert api_client.get("/static/app.js").status_code == 200


def test_woocommerce_webhook_route_removed(api_client):
    assert api_client.post("/webhooks/woocommerce", data={"webhook_id": "42"}).status_code == 404
    assert api_client.post("/webhooks/woocommerce", json={"id": 1}).status_code == 404
