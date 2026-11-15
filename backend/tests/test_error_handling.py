import pytest
from app.core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from fastapi import APIRouter
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError

ALLOWED_ORIGIN = "http://localhost:5173"


class Payload(BaseModel):
    name: str
    quantity: int


@pytest.fixture
def error_client(fresh_app):
    router = APIRouter()

    @router.get("/boom/not-found")
    def not_found():
        raise NotFoundError("Product not found.")

    @router.get("/boom/conflict")
    def conflict():
        raise ConflictError("SKU already exists.", details={"field": "sku"})

    @router.get("/boom/business-rule")
    def business_rule():
        raise BusinessRuleError("Insufficient stock.")

    @router.get("/boom/integrity")
    def integrity():
        raise IntegrityError("INSERT ...", {}, Exception("Duplicate entry 'x' for key 'uq_secret'"))

    @router.get("/boom/operational")
    def operational():
        raise OperationalError("SELECT 1", {}, Exception("connection refused at db-host"))

    @router.get("/boom/sqlalchemy")
    def generic_db():
        raise SQLAlchemyError("something internal")

    @router.get("/boom/unhandled")
    def unhandled():
        raise RuntimeError("super secret internal detail")

    @router.post("/boom/validate")
    def validate(payload: Payload):
        return payload

    fresh_app.include_router(router)
    with TestClient(fresh_app) as c:
        yield c


def assert_error_shape(response, status, code):
    assert response.status_code == status
    body = response.json()
    assert set(body) == {"error", "request_id"}
    assert body["error"]["code"] == code
    assert body["error"]["message"]
    assert body["request_id"] == response.headers["X-Request-ID"]
    return body


def test_not_found_error(error_client):
    body = assert_error_shape(error_client.get("/boom/not-found"), 404, "not_found")
    assert body["error"]["message"] == "Product not found."


def test_conflict_error_with_details(error_client):
    body = assert_error_shape(error_client.get("/boom/conflict"), 409, "conflict")
    assert body["error"]["details"] == {"field": "sku"}


def test_business_rule_error(error_client):
    assert_error_shape(error_client.get("/boom/business-rule"), 422, "business_rule_violation")


def test_unknown_route_uses_standard_shape(error_client):
    assert_error_shape(error_client.get("/does-not-exist"), 404, "not_found")


def test_wrong_method_uses_standard_shape(error_client):
    assert_error_shape(error_client.post("/api/v1/health"), 405, "method_not_allowed")


def test_validation_error_lists_fields_and_does_not_echo_input(error_client):
    response = error_client.post("/boom/validate", json={"name": "Kurti", "quantity": "not-a-number"})
    body = assert_error_shape(response, 422, "validation_error")
    fields = [d["field"] for d in body["error"]["details"]]
    assert "body.quantity" in fields
    assert "not-a-number" not in response.text


def test_integrity_error_becomes_409_without_internals(error_client):
    response = error_client.get("/boom/integrity")
    assert_error_shape(response, 409, "conflict")
    assert "uq_secret" not in response.text


def test_operational_error_becomes_503_without_internals(error_client):
    response = error_client.get("/boom/operational")
    assert_error_shape(response, 503, "database_unavailable")
    assert "db-host" not in response.text


def test_other_database_error_becomes_500(error_client):
    response = error_client.get("/boom/sqlalchemy")
    assert_error_shape(response, 500, "database_error")
    assert "something internal" not in response.text


def test_unhandled_exception_returns_generic_500(error_client):
    response = error_client.get("/boom/unhandled")
    assert_error_shape(response, 500, "internal_error")
    assert "super secret" not in response.text
    assert "Traceback" not in response.text


# --- CORS ---


def test_cors_preflight_allowed_origin(client):
    response = client.options(
        "/api/v1/health",
        headers={"Origin": ALLOWED_ORIGIN, "Access-Control-Request-Method": "GET"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_cors_disallowed_origin_gets_no_cors_headers(client):
    response = client.get("/api/v1/health", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_cors_headers_present_on_500_responses(error_client):
    response = error_client.get("/boom/unhandled", headers={"Origin": ALLOWED_ORIGIN})
    assert response.status_code == 500
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_request_id_header_is_exposed_to_browsers(client):
    response = client.get("/api/v1/health", headers={"Origin": ALLOWED_ORIGIN})
    assert "x-request-id" in response.headers["access-control-expose-headers"].lower()
