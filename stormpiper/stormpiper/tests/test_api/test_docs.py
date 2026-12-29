import pytest


def test_docs(admin_client):
    response = admin_client.get("/api/docs")
    assert response.status_code == 200


# The front end builds its tables and forms from these schemas, and finds them by name.
@pytest.mark.parametrize(
    "schema",
    ["ResultView", "TMNTView", "SubbasinInfoView", "TMNTFacilityCostPatch"],
)
def test_openapi_has_schema_for_front_end(client, schema):
    response = client.get("/openapi.json")

    assert response.status_code == 200, response.content
    assert response.json()["components"]["schemas"][schema]["properties"]
