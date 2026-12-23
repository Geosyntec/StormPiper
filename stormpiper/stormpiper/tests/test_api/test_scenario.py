import re

import pytest
import sqlalchemy as sa
from pydantic_core import to_json

from stormpiper.database.connection import engine

from .. import utils as test_utils


@pytest.mark.parametrize(
    "create_blob, patch_blob, exp_attrs",
    [
        (
            {"name": "empty scenario"},
            {"name": "empty scenario patched"},
            {"name": "empty scenario patched"},
        ),
        (
            {"name": "tmnt only scenario"},
            {
                "input": {
                    "tmnt_facility_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {
                                    "node_id": "bmp-01",
                                    "facility_type": "bioretention_with_partial_infiltration_simple",
                                    "captured_pct": 80,
                                    "retained_pct": 20,
                                },
                                "geometry": {
                                    "type": "Point",
                                    "coordinates": [-122.473, 47.255],
                                },
                            }
                        ],
                    }
                }
            },
            {"structural_tmnt": [{"node_id": "bmp-01", "captured_pct": 80}]},
        ),
        (
            {"name": "tmnt only scenario - cost"},
            {
                "input": {
                    "tmnt_facility_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {
                                    "node_id": "bmp-01",
                                    "facility_type": "bioretention_with_partial_infiltration_simple",
                                    "captured_pct": 80,
                                    "retained_pct": 20,
                                    "capital_cost": 450000,
                                    "om_cost_per_yr": 6000,
                                    "replacement_cost": 225000,
                                    "lifespan_yrs": 15,
                                },
                                "geometry": {
                                    "type": "Point",
                                    "coordinates": [-122.473, 47.255],
                                },
                            }
                        ],
                    }
                }
            },
            {
                "structural_tmnt": [
                    {"node_id": "bmp-01", "present_value_total_cost": 1500255.0}
                ]
            },
        ),
        (
            {"name": "tmnt scenario"},
            {
                "input": {
                    "delineation_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {"name": "delin-01", "relid": "bmp-01"},
                                "geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [-122.473, 47.25],
                                            [-122.466, 47.25],
                                            [-122.466, 47.255],
                                            [-122.473, 47.255],
                                            [-122.473, 47.25],
                                        ]
                                    ],
                                },
                            },
                            {
                                "type": "Feature",
                                "properties": {"name": "delin-02", "relid": "bmp-01"},
                                "geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [-122.473, 47.25],
                                            [-122.466, 47.25],
                                            [-122.466, 47.255],
                                            [-122.473, 47.255],
                                            [-122.473, 47.25],
                                        ]
                                    ],
                                },
                            },
                        ],
                    },
                    "tmnt_facility_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {
                                    "node_id": "bmp-01",
                                    "facility_type": "bioretention_with_partial_infiltration_simple",
                                    "captured_pct": 80,
                                    "retained_pct": 20,
                                },
                                "geometry": {
                                    "type": "Point",
                                    "coordinates": [-122.473, 47.255],
                                },
                            }
                        ],
                    },
                },
            },
            {
                "name": "tmnt scenario",
                "lgu_load": None,
                "lgu_boundary": None,
                "delin_load": None,
                "structural_tmnt": [{"node_id": "bmp-01", "captured_pct": 80}],
                "graph_edge": None,
                "structural_tmnt_result": None,
            },
        ),
    ],
)
def test_scenario_crud(client, create_blob, patch_blob, exp_attrs):
    route = "/api/rest/scenario"
    cresponse = client.post(route, json=create_blob)

    id_ = cresponse.json()["id"]
    route_id = route + f"/{id_}"

    presponse = client.patch(route_id, json=patch_blob)

    gresponse = client.get(route_id)

    ## cleanup
    dresponse = client.delete(route_id)

    for r in [cresponse, gresponse, presponse, dresponse]:
        assert r.status_code < 400, r.content

    gjson = gresponse.json()
    for k, v in exp_attrs.items():
        res = gjson.get(k)
        if k == "structural_tmnt":
            for dct in v:
                node_id = dct["node_id"]
                gdct = [d for d in res if d.get("node_id") == node_id].pop()
                for stk, stv in dct.items():
                    gv = gdct.get(stk)
                    if isinstance(stv, (float)):
                        assert abs((stv - gv) / stv) < 0.01, (gv, stv, gdct)
                    else:
                        assert gv == stv, (gv, stv, gdct)
        else:
            assert res == v, (res, v, gjson)


@pytest.mark.parametrize(
    "id_, field, rsp_status, rsp_data",
    [
        ("00000000-0000-4000-8000-000000000001", "name", 200, "delin only"),
        ("00b77cfe-228e-4cb5-b4bb-b2bc18976a2e", "name", 404, None),  # no id
        ("00000000-0000-4000-8000-000000000001", "bad", 404, None),  # no field
    ],
)
def test_scenario_details(client, id_, field, rsp_status, rsp_data):
    route = f"/api/rest/scenario/{id_}/{field}"
    response = client.get(route)

    assert response.status_code == rsp_status, response.content
    if rsp_data:
        assert response.json() == rsp_data, response.content


DELIN_ONLY_ID = "00000000-0000-4000-8000-000000000001"
DELIN_ONLY = next(s for s in test_utils.tacoma_scenarios() if s["name"] == "delin only")


@pytest.mark.parametrize(
    "field, exp",
    [
        ("id", DELIN_ONLY_ID),  # a UUID comes back as text
        ("info", None),  # an empty field comes back as null
        ("name", "delin only"),
    ],
)
def test_scenario_details_json(client, field, exp):
    response = client.get(f"/api/rest/scenario/{DELIN_ONLY_ID}/{field}")

    assert response.status_code == 200, response.content
    assert response.headers["content-type"] == "application/json"
    assert response.json() == exp, response.content


@pytest.mark.parametrize(
    "field",
    [
        "input",  # a JSON object
        "lgu_load",  # a JSON list
    ],
)
def test_scenario_details_json_numbers_unchanged(client, field):
    # The seed file is not the reference: the tests that solve the seeded
    # scenarios store new results in them.
    with engine.begin() as conn:
        query = sa.text(f'select "{field}" from scenario where id = :id')
        stored = conn.execute(query, {"id": DELIN_ONLY_ID}).scalar_one()
    assert stored, "the seeded scenario must have this field"

    response = client.get(f"/api/rest/scenario/{DELIN_ONLY_ID}/{field}")

    assert response.status_code == 200, response.content
    assert response.headers["content-type"] == "application/json"
    assert response.json() == stored, response.content


@pytest.mark.parametrize("field", ["time_created", "result_time_updated"])
def test_scenario_details_datetime(client, field):
    response = client.get(f"/api/rest/scenario/{DELIN_ONLY_ID}/{field}")

    assert response.status_code == 200, response.content
    # The front end parses this text, e.g. "2026-12-18T05:54:44.138290+00:00".
    iso_utc = r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(\.\d+)?\+00:00"
    assert re.fullmatch(iso_utc, response.json()), response.content


def test_scenario_saved_again_unchanged_keeps_hashes(client):
    route = "/api/rest/scenario"
    blob = {"name": "saved again", "input": DELIN_ONLY["input"]}
    route_id = f"{route}/{client.post(route, json=blob).json()['id']}"

    def save_again():
        stored = client.get(route_id).json()["input"]
        response = client.patch(route_id, json={"input": stored})
        assert response.status_code == 200, response.content
        return response.json()

    before = save_again()  # the first save rewrites the delineations
    after = save_again()

    ## cleanup
    client.delete(route_id)

    # A changed hash clears the scenario's results, so they must be solved again.
    for k in ["input_hash", "loading_hash", "input_time_updated"]:
        assert after[k] == before[k], k


@pytest.mark.parametrize(
    "blob, exp_pv",
    [
        (
            {
                "name": "tmnt scenario no costs",
                "input": {
                    "tmnt_facility_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {
                                    "node_id": "bmp-01",
                                    "facility_type": "bioretention_with_partial_infiltration_simple",
                                    "captured_pct": 80,
                                    "retained_pct": 20,
                                },
                                "geometry": {
                                    "type": "Point",
                                    "coordinates": [-122.473, 47.255],
                                },
                            },
                        ],
                    },
                },
            },
            False,
        ),
        (
            {
                "name": "tmnt scenario with costs",
                "input": {
                    "tmnt_facility_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {
                                    "node_id": "bmp-01",
                                    "facility_type": "bioretention_with_partial_infiltration_simple",
                                    "captured_pct": 80,
                                    "retained_pct": 20,
                                    "capital_cost": 250000,
                                    "om_cost_per_yr": 6000,
                                    "lifespan_yrs": 30,
                                    "replacement_cost": 180000,
                                },
                                "geometry": {
                                    "type": "Point",
                                    "coordinates": [-122.473, 47.255],
                                },
                            },
                        ],
                    },
                },
            },
            True,
        ),
    ],
)
def test_tmnt_only_scenario(client, blob, exp_pv):
    route = "/api/rest/scenario"
    cresponse = client.post(route, json=blob)

    id_ = cresponse.json()["id"]
    route_id = route + f"/{id_}"

    gresponse = client.get(route_id)

    ## cleanup
    _ = client.delete(route_id)

    scenario_data = gresponse.json()

    structural_tmnt = scenario_data.get("structural_tmnt", None)
    assert structural_tmnt is not None, scenario_data
    assert len(structural_tmnt) == 1, structural_tmnt
    tmnt_table = structural_tmnt[0]

    pv = tmnt_table.get("present_value_total_cost", None)
    if exp_pv:
        assert pv is not None, tmnt_table
        assert isinstance(pv, (int, float)), tmnt_table
    else:
        assert pv is None, tmnt_table


@pytest.mark.parametrize(
    "blob",
    [
        (
            {
                "name": "tmnt scenario with costs",
                "input": {
                    "delineation_collection": {
                        "type": "FeatureCollection",
                        "features": [
                            {
                                "type": "Feature",
                                "properties": {"name": "delin-01"},
                                "geometry": {
                                    "type": "Polygon",
                                    "coordinates": [
                                        [
                                            [-122.473, 47.250],
                                            [-122.466, 47.250],
                                            [-122.466, 47.255],
                                            [-122.473, 47.255],
                                            [-122.473, 47.250],
                                        ]
                                    ],
                                },
                            }
                        ],
                    }
                },
            }
        )
    ],
)
def test_delin_only_scenario(client, blob):
    route = "/api/rest/scenario"
    cresponse = client.post(route, json=blob)

    id_ = cresponse.json()["id"]
    route_id = route + f"/{id_}"

    gresponse = client.get(route_id)

    ## cleanup
    _ = client.delete(route_id)

    scenario_data = gresponse.json()

    delineation_collection = scenario_data.get("input", {}).get(
        "delineation_collection", None
    )
    scenario_data_dump = to_json(scenario_data, indent=2).decode()
    assert delineation_collection is not None, scenario_data_dump

    features = delineation_collection.get("features", [])
    assert len(features) > 0, scenario_data_dump

    delin = features[0]
    properties = delin.get("properties", {})
    assert properties, scenario_data_dump
    assert properties.get("node_id", None) is not None
    assert properties.get("altid", None) is not None


def test_scenario_solve_id(client):
    response = client.get("/api/rest/scenario")

    ids = [
        "00000000-0000-4000-8000-000000000000",
        "00000000-0000-4000-8000-000000000001",
        "00000000-0000-4000-8000-000000000002",
    ]

    scenarios = [dct for dct in response.json() if dct["id"] in ids]

    for scenario in scenarios:
        scenario_id = scenario["id"]
        response = client.post(f"/api/rpc/solve_scenario/{scenario_id}")
        task_id = response.json()["task_id"]

        task_response = test_utils.poll_testclient_url(
            client, f"/api/rest/tasks/{task_id}", timeout=60
        )

        if task_response:
            rjson = task_response.json()
            assert rjson.get("status", "").lower() == "success"
        else:  # pragma: no cover
            response = client.get(f"/api/rest/tasks/{task_id}")

            raise ValueError(
                f"Task timed out or failed for scenario {scenario['name']}. {response.content}"
            )
