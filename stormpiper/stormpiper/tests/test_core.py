import pytest

from stormpiper.bg_utils.util import generate_lock
from stormpiper.core.utils import get_data_hash
from stormpiper.tests.utils import tacoma_scenarios

SCENARIOS = {scenario["name"]: scenario for scenario in tacoma_scenarios()}


# Each scenario stores the hash of its input. If the same data gets a different
# hash, every scenario looks edited on its next save and its results are cleared.
@pytest.mark.parametrize(
    "data, exp",
    [
        (
            {"b": 1, "a": [1.5, 2]},
            "cb2be0eb9f8a85942658b8ead5ec9d4da733c24ec36a6230a93b7d240b63a837",
        ),
        (
            {"z": {"b": 1, "a": 2}, "a": [{"d": 1, "c": 2}]},
            "30c7456111a655707102c6d377ea8f955daa1e943d1de97412564a9f2336124c",
        ),
        (
            {
                "small": 5e-05,
                "smaller": 1e-07,
                "large": 1e16,
                "whole": 1.0,
                "negative zero": -0.0,
                "long": 0.1 + 0.2,
            },
            "35c01d65892c762634aab25ebb4aeb4aff6ef551521b496d29402bb1dcd84628",
        ),
        (
            {"big": 123456789012345678, "negative": -42, "zero": 0},
            "f47c5df670b0ac8fcad42ccb83fd74252a388b217952ef3991c3b38dbf94227c",
        ),
        (
            {"text": "é ünïcode ✓", "none": None, "true": True, "false": False},
            "a23c2b1c99960c05d4ae880ecbbeeff1cb525a48820423e7fd0c6024afecb2ae",
        ),
    ],
)
def test_get_data_hash(data, exp):
    assert get_data_hash(data) == exp


@pytest.mark.parametrize("name", ["delin only", "tmnt scenario"])
def test_get_data_hash_stored_loading_hash(name):
    scenario = SCENARIOS[name]
    delineations = scenario["input"]["delineation_collection"]

    assert get_data_hash(delineations) == scenario["loading_hash"]


def test_get_data_hash_stored_input_hash():
    scenario = SCENARIOS["tmnt only"]

    assert get_data_hash(scenario["input"]) == scenario["input_hash"]


# The lock stops a second run of a task that is already queued with the same data.
@pytest.mark.parametrize(
    "kwargs, same",
    [
        ({"force": False, "data": {"b": [{"d": 1, "c": 2}], "a": 1}}, True),
        ({"data": {"a": 1, "b": [{"c": 2, "d": 1}]}, "force": True}, False),
    ],
)
def test_generate_lock_ignores_key_order(kwargs, same):
    lock = generate_lock(
        "task", [], {"data": {"a": 1, "b": [{"c": 2, "d": 1}]}, "force": False}
    )

    assert (generate_lock("task", [], kwargs) == lock) is same
