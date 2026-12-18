import uuid
from collections.abc import Iterator
from functools import cache

import pytest
from fastapi.testclient import TestClient

from stormpiper.apps.ratelimiter.backends.simple import MemoryBackend
from stormpiper.database.connection import engine, get_async_session
from stormpiper.earth_engine import get_tile_registry
from stormpiper.email_helper import email
from stormpiper.factory import create_app

from . import utils


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "integration: mark test as requiring a data connection"
    )


def new_client(app) -> TestClient:
    """A client with its own address, so that tests do not share one rate limit."""
    return TestClient(app, client=(str(uuid.uuid4()), 50000))


@pytest.fixture(scope="session")
def db():
    utils.seed_db(engine)
    yield


@pytest.fixture(scope="session")
def app(db):
    # One app for the whole run, because building it is slow. Its rate limiter
    # counts each client address on its own, and `new_client` gives every client
    # a new address, so tests do not use up each other's limits.
    # The clients of this app each run their own event loop, and neither the
    # database session nor the rate limiter's redis connection can change loops.
    app = create_app(ratelimit_backend=MemoryBackend())
    app.dependency_overrides[get_async_session] = utils.get_async_session
    return app


@pytest.fixture(scope="session")
def access_token(app):
    # A login checks an Argon2 hash, which is slow, so each user logs in once a run.
    @cache
    def get(login) -> str:
        with new_client(app) as client:
            return login(client)["access_token"]

    return get


def logged_in(app, access_token: str) -> Iterator[TestClient]:
    with new_client(app) as client:
        client.headers = {"Authorization": f"Bearer {access_token}"}
        yield client


@pytest.fixture
def readonly_token(readonly_client):
    return utils.get_my_data(readonly_client).get("readonly_token", None)


@pytest.fixture
def public_token(reg_public_client):
    return utils.get_my_data(reg_public_client).get("readonly_token", None)


@pytest.fixture
def client(app, access_token):
    yield from logged_in(app, access_token(utils.user_token))


@pytest.fixture
def admin_client(app, access_token):
    yield from logged_in(app, access_token(utils.admin_token))


@pytest.fixture
def user_admin_client(app, access_token):
    yield from logged_in(app, access_token(utils.user_admin_token))


@pytest.fixture
def readonly_client(app, access_token):
    yield from logged_in(app, access_token(utils.reader_token))


@pytest.fixture
def reg_public_client(app, access_token):
    yield from logged_in(app, access_token(utils.public_token))


@pytest.fixture
def public_client(app):
    with new_client(app) as client:
        yield client


@pytest.fixture
def client_local(db):
    class Reg:
        def get(self, *args):
            return "./ping"

    def override_get_tile_registry():
        return Reg()

    app = create_app()
    app.dependency_overrides[get_tile_registry] = override_get_tile_registry

    with new_client(app) as client:
        yield client


class ClientLookup:
    """Gives a test the client fixture it names, and builds no other client."""

    aliases = {"editor_client": "client"}

    def __init__(self, request: pytest.FixtureRequest):
        self.request = request

    def __getitem__(self, name: str) -> TestClient:
        return self.request.getfixturevalue(self.aliases.get(name, name))

    def get(self, name: str) -> TestClient:
        return self[name]


@pytest.fixture
def client_lookup(request):
    return ClientLookup(request)


@pytest.fixture()
def mock_send_email_to_user(monkeypatch):
    async def _mock_send_email(*args, **kwargs):
        print("fake email sent.")
        return

    monkeypatch.setattr(email, "send_email_to_user", _mock_send_email)
