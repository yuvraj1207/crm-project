from datetime import datetime

from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.database import get_db
from app.db.models import User
from app.main import app
from scripts.seed import seed_demo_data


def _client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def _seed_users(db_session):
    users = [
        ("admin", "admin@crm.local", "Admin User", "admin", "Admin@123"),
        ("manager", "manager@crm.local", "Manager User", "manager", "Manager@123"),
        ("agent", "agent@crm.local", "Support Agent", "support_agent", "Agent@123"),
    ]
    for username, email, full_name, role, raw_pw in users:
        if db_session.query(User).filter_by(username=username).first() is None:
            db_session.add(
                User(
                    username=username,
                    email=email,
                    full_name=full_name,
                    role=role,
                    password_hash=hash_password(raw_pw),
                    is_active=True,
                    created_at=datetime.now(),
                )
            )
    db_session.commit()


def _login_headers(client: TestClient, username: str, password: str) -> dict[str, str]:
    resp = client.post("/auth/login", json={"username": username, "password": password})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_unauthenticated_and_spa_routes(db_session):
    _seed_users(db_session)
    client = _client(db_session)
    try:
        # Protected endpoints require auth (401)
        for path in [
            "/auth/me",
            "/customers",
            "/orders",
            "/database/tables",
            "/users",
        ]:
            assert client.get(path).status_code == 401, f"Expected 401 for {path}"

        # Removed AI Support, System Testing & WooCommerce webhook routes return 404
        for removed_path in ["/agent/drafts", "/system/checks", "/webhooks/woocommerce/events"]:
            assert client.get(removed_path).status_code == 404, f"Expected 404 for {removed_path}"

        # Public health & SPA browser navigation routes return 200 HTML
        assert client.get("/health").status_code == 200
        for spa_path in ["/login", "/dashboard", "/customers", "/database", "/users"]:
            html_resp = client.get(spa_path, headers={"Accept": "text/html"})
            assert html_resp.status_code == 200
            assert "WooCommerce CRM" in html_resp.text
    finally:
        app.dependency_overrides.clear()


def test_rbac_admin_manager_support_agent(db_session):
    _seed_users(db_session)
    seed_demo_data(db_session)
    client = _client(db_session)

    try:
        admin_h = _login_headers(client, "admin", "Admin@123")
        manager_h = _login_headers(client, "manager", "Manager@123")
        agent_h = _login_headers(client, "agent", "Agent@123")

        # 1. Admin has full access
        assert client.get("/users", headers=admin_h).status_code == 200
        assert client.get("/database/tables", headers=admin_h).status_code == 200
        users_table = client.get("/database/tables/users", headers=admin_h)
        assert users_table.status_code == 200
        assert "password_hash" not in users_table.json()["columns"]

        created_cust = client.post(
            "/customers",
            json={"email": "new.vip@example.com", "first_name": "New", "last_name": "VIP"},
            headers=admin_h,
        )
        assert created_cust.status_code == 201
        new_cust_id = created_cust.json()["id"]

        # 2. Manager: business ops allowed, admin endpoints forbidden (403)
        assert client.get("/customers?page=1&limit=10", headers=manager_h).status_code == 200
        assert client.get("/orders?page=1&limit=10", headers=manager_h).status_code == 200
        assert client.get("/database/tables", headers=manager_h).status_code == 403
        assert client.get("/users", headers=manager_h).status_code == 403
        assert client.delete(f"/customers/{new_cust_id}", headers=manager_h).status_code == 403

        # 3. Support Agent: limited access
        assert client.get("/customers?page=1&limit=5", headers=agent_h).status_code == 200
        assert client.get("/orders?page=1&limit=5", headers=agent_h).status_code == 200
        assert client.get("/database/tables", headers=agent_h).status_code == 403
        assert client.get("/users", headers=agent_h).status_code == 403
        assert client.delete(f"/customers/{new_cust_id}", headers=agent_h).status_code == 403

        # Admin can delete the newly created customer (no orders)
        assert client.delete(f"/customers/{new_cust_id}", headers=admin_h).status_code == 200
    finally:
        app.dependency_overrides.clear()
