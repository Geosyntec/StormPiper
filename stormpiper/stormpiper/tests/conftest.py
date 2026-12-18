import uuid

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


@pytest.fixture
def readonly_token(app):
    token = ""
    with new_client(app) as client:
        user_token = utils.reader_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        readonly_user_data = utils.get_my_data(client)
        token = readonly_user_data.get("readonly_token", None)
    return token


@pytest.fixture
def public_token(app):
    token = ""
    with new_client(app) as client:
        user_token = utils.public_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        readonly_user_data = utils.get_my_data(client)
        token = readonly_user_data.get("readonly_token", None)
    return token


@pytest.fixture
def client(app):
    with new_client(app) as client:
        user_token = utils.user_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        yield client


@pytest.fixture
def admin_client(app):
    with new_client(app) as client:
        user_token = utils.admin_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        yield client


@pytest.fixture
def user_admin_client(app):
    with new_client(app) as client:
        user_token = utils.user_admin_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        yield client


@pytest.fixture
def readonly_client(app):
    with new_client(app) as client:
        user_token = utils.reader_token(client)
        client.headers = {"Authorization": f"Bearer {user_token['access_token']}"}
        yield client


@pytest.fixture
def reg_public_client(app):
    with new_client(app) as client:
        token = utils.public_token(client)
        client.headers = {"Authorization": f"Bearer {token['access_token']}"}
        yield client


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
