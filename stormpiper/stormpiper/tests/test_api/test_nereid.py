import pytest
from fastapi.routing import iter_route_contexts

from stormpiper.database.connection import get_async_session

from .. import utils as test_utils

ROUTE = "/api/nereid/api/v1/network/validate"
GRAPH = {
    "directed": True,
    "nodes": [{"id": "A"}, {"id": "B"}],
    "edges": [{"source": "A", "target": "B"}],
}


@pytest.fixture(autouse=True)
def nereid_db_session(app, monkeypatch):
    # nereid is mounted as an app of its own, so the overrides of `app` do not
    # reach it, and it needs the same database session override to check users.
    routes = iter_route_contexts(app.routes)
    nereid = next(route.app for route in routes if route.name == "nereid")
    monkeypatch.setitem(
        nereid.dependency_overrides, get_async_session, test_utils.get_async_session
    )


def test_nereid_validates_a_network(admin_client):
    response = admin_client.post(ROUTE, json=GRAPH)

    assert response.status_code == 200, response.content
    rjson = response.json()
    assert rjson["status"] == "SUCCESS", rjson
    assert rjson["data"]["isvalid"], rjson


@pytest.mark.parametrize("client_name", ["client", "readonly_client", "public_client"])
def test_nereid_refuses_users_below_admin(client_lookup, client_name):
    response = client_lookup[client_name].post(ROUTE, json=GRAPH)

    assert response.status_code == 401, response.content
