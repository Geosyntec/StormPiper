from copy import deepcopy

import pytest

from stormpiper.models.scenario_validator import scenario_validator
from stormpiper.src import scenario
from stormpiper.tests.utils import tacoma_scenarios

SCENARIOS = tacoma_scenarios()

TMNT_SCENARIO = [dct for dct in SCENARIOS if dct["name"] == "tmnt scenario"].pop()
MOD_TMNT = deepcopy(TMNT_SCENARIO)
MOD_TMNT["input"]["tmnt_facility_collection"]["features"][0]["properties"][
    "captured_pct"
] = 81


@pytest.mark.parametrize(
    "data, exp",
    [
        (
            {"name": "empty scenario"},
            {"name": "empty scenario"},
        ),
        (
            MOD_TMNT,
            {"name": "tmnt scenario"},
        ),
    ],
)
def test_scenario_solve_scenario_data(data, exp):
    valid_model = scenario_validator(scenario=data)
    updated_scenario = scenario.solve_scenario_data(data=valid_model.model_dump())
    for k, v in exp.items():
        assert updated_scenario[k] == v, (k, v, updated_scenario[k])


# Celery releases a task's lock with the arguments it still holds after the solve. If
# the solve changes them, the lock stays, and a retry gets the failed task back.
def test_scenario_solve_does_not_change_its_data(db):
    data = scenario_validator(scenario=deepcopy(TMNT_SCENARIO)).model_dump()
    data["structural_tmnt_result"] = None
    before = deepcopy(data)

    solved = scenario.solve_scenario_data(data=data)

    assert solved["structural_tmnt_result"]
    assert data == before
