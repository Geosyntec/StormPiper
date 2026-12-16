import pytest

import stormpiper.bg_worker as bg


@pytest.mark.parametrize(
    "route",
    ["/app", "/", "/app/map/tmnt/SWFA-100030"],
)
def test_frontend_app(client, route):
    response = client.get(route)
    assert response.status_code == 200, (
        response,
        response.content,
        response.status_code,
    )


@pytest.mark.parametrize("client_name", ["client", "client_local"])
def test_ping(client_lookup, client_name):
    client = client_lookup[client_name]
    response = client.get("/ping")
    assert response.status_code == 200, (
        response,
        response.content,
        response.status_code,
    )
    data = response.json()
    # make sure api doesn't retutn an error json response
    assert "version" in data, data


def test_ping_works_without_the_worker(client, monkeypatch):
    # The probes call /ping, so it must not depend on the worker.
    monkeypatch.setattr(bg, "ping", None)
    assert client.get("/ping").status_code == 200


@pytest.mark.parametrize(
    "replies, status_code",
    [([], 503), ([{"celery@worker": {"ok": "pong"}}], 200)],
)
def test_ping_checks_the_worker_when_asked(client, monkeypatch, replies, status_code):
    # The uptime check calls /ping?worker=true.
    monkeypatch.setattr(bg.celery_app.control, "ping", lambda **kwargs: replies)
    assert client.get("/ping?worker=true").status_code == status_code


def test_docs_token_url_is_a_route(client):
    spec = client.get("/openapi.json").json()
    flows = spec["components"]["securitySchemes"]["OAuth2PasswordBearer"]["flows"]

    assert flows["password"]["tokenUrl"] in spec["paths"], flows


WRONG_LOGIN = {"data": {"username": "nobody@example.com", "password": "wrong"}}


@pytest.mark.parametrize(
    "route, kwargs, status_code",
    [
        ("/auth/jwt-bearer/login", WRONG_LOGIN, 400),
        ("/auth/jwt-cookie/login", WRONG_LOGIN, 400),
        ("/auth/forgot-password", {"json": {"email": "nobody@example.com"}}, 202),
    ],
)
def test_auth_rate_limit(public_client, route, kwargs, status_code):
    statuses = [public_client.post(route, **kwargs).status_code for _ in range(31)]

    assert statuses[0] == status_code, statuses
    assert statuses[-1] == 429, statuses  # at most 30 requests a minute get through
