from fastapi.testclient import TestClient


def setup_owner(client: TestClient, email: str = "owner@example.com") -> dict:
    response = client.post(
        "/api/v1/auth/setup",
        json={"email": email, "full_name": "Boutique Owner", "password": "owner-password-123"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_owner_setup_is_one_time_and_returns_access_token(auth_client: TestClient):
    first = setup_owner(auth_client)
    assert first["token_type"] == "bearer"
    assert first["user"]["role"] == "owner"
    assert len(first["access_token"]) > 30

    second = auth_client.post(
        "/api/v1/auth/setup",
        json={"email": "second@example.com", "full_name": "Second Owner", "password": "owner-password-123"},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "conflict"


def test_login_me_and_logout(auth_client: TestClient):
    owner = setup_owner(auth_client)
    invalid = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    assert invalid.status_code == 401

    logged_in = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "OWNER@example.com", "password": "owner-password-123"},
    )
    assert logged_in.status_code == 200
    token = logged_in.json()["access_token"]
    assert logged_in.json()["user"]["id"] == owner["user"]["id"]

    me = auth_client.get("/api/v1/auth/me", headers=auth_header(token))
    assert me.status_code == 200
    assert me.json()["email"] == "owner@example.com"
    assert "password" not in me.text
    assert "password_hash" not in me.text

    logged_out = auth_client.post("/api/v1/auth/logout", headers=auth_header(token))
    assert logged_out.status_code == 200
    assert logged_out.json()["message"] == "Logged out successfully."


def test_protected_routes_reject_missing_and_invalid_tokens(auth_client: TestClient):
    setup_owner(auth_client)
    missing = auth_client.get("/api/v1/auth/me")
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"

    invalid = auth_client.get("/api/v1/auth/me", headers=auth_header("not-a-jwt"))
    assert invalid.status_code == 401
    assert invalid.json()["error"]["code"] == "unauthorized"


def test_owner_admin_and_staff_authorization(auth_client: TestClient):
    owner = setup_owner(auth_client)
    owner_headers = auth_header(owner["access_token"])

    admin = auth_client.post(
        "/api/v1/users",
        headers=owner_headers,
        json={
            "email": "admin@example.com",
            "full_name": "Boutique Admin",
            "password": "admin-password-123",
            "role": "admin",
        },
    )
    assert admin.status_code == 201
    admin_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "admin-password-123"},
    ).json()
    admin_headers = auth_header(admin_login["access_token"])

    staff = auth_client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "staff@example.com",
            "full_name": "Boutique Staff",
            "password": "staff-password-123",
            "role": "staff",
        },
    )
    assert staff.status_code == 201
    staff_login = auth_client.post(
        "/api/v1/auth/login",
        json={"email": "staff@example.com", "password": "staff-password-123"},
    ).json()
    staff_headers = auth_header(staff_login["access_token"])

    assert auth_client.get("/api/v1/users", headers=owner_headers).status_code == 200
    assert auth_client.get("/api/v1/users", headers=admin_headers).status_code == 200
    assert auth_client.get("/api/v1/users", headers=staff_headers).status_code == 403

    forbidden_admin = auth_client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "another-admin@example.com",
            "full_name": "Another Admin",
            "password": "admin-password-123",
            "role": "admin",
        },
    )
    assert forbidden_admin.status_code == 403


def test_password_policy_is_enforced(auth_client: TestClient):
    response = auth_client.post(
        "/api/v1/auth/setup",
        json={"email": "owner@example.com", "full_name": "Owner", "password": "short"},
    )
    assert response.status_code == 422
