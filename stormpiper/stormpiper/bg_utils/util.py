from hashlib import md5

from pydantic_core import to_json

from stormpiper.core.utils import sort_keys


def generate_lock(
    task_name,
    task_args=None,
    task_kwargs=None,
    key_prefix="SINGLETONLOCK_",
):
    args = to_json(sort_keys(task_args or []), fallback=str)
    kwargs = to_json(sort_keys(task_kwargs or {}), fallback=str)
    task_hash = md5(task_name.encode() + args + kwargs).hexdigest()
    return key_prefix + task_hash
