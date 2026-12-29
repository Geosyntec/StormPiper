import pytest

from stormpiper.bg_utils.util import generate_lock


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
