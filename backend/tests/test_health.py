from sqlalchemy.exc import OperationalError

API = "/api/v1"


def test_health_returns_ok(client):
    response = client.get(f"{API}/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["environment"] == "testing"
    assert body["app"]
    assert body["version"]
    assert body["timestamp"]


def test_health_does_not_touch_the_database(client, fake_db):
    # No get_db override and no DB running required: liveness must not query the database.
    assert client.get(f"{API}/health").status_code == 200


def test_response_has_generated_request_id(client):
    response = client.get(f"{API}/health")
    assert len(response.headers["X-Request-ID"]) >= 8


def test_safe_client_request_id_is_echoed(client):
    response = client.get(f"{API}/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"


def test_unsafe_client_request_id_is_replaced(client):
    response = client.get(f"{API}/health", headers={"X-Request-ID": "bad id\twith spaces"})
    assert response.headers["X-Request-ID"] != "bad id\twith spaces"


def test_database_health_ok(client_with_fake_db, fake_db):
    response = client_with_fake_db.get(f"{API}/health/db")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
    fake_db.execute.assert_called_once()


def test_database_health_returns_503_without_leaking_details(client_with_fake_db, fake_db):
    fake_db.execute.side_effect = OperationalError(
        "SELECT 1", {}, Exception("Can't connect to MySQL server on 'secret-host.internal'")
    )
    response = client_with_fake_db.get(f"{API}/health/db")
    assert response.status_code == 503
    body = response.json()
    assert body["error"]["code"] == "service_unavailable"
    assert body["request_id"]
    assert "secret-host" not in response.text
