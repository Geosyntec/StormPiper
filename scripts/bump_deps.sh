#!/bin/bash

# Recompiles the pinned requirements files.
#
# With no names, every package moves to its newest version:
#
#     scripts/bump_deps.sh
#
# With names, only those packages move and every other pin is kept:
#
#     scripts/bump_deps.sh fastapi starlette

set -e

pip install -U "uv>=0.9,<0.10"

python_version=3.11.14

upgrades=(--upgrade)
if [ $# -gt 0 ]; then
    upgrades=()
    for package in "$@"; do
        upgrades+=(--upgrade-package "$package")
    done
fi

# app
uv pip compile requirements/requirements_unpinned.txt \
    -o requirements/requirements.txt \
    --python-version "$python_version" \
    --custom-compile-command "uv pip compile requirements/requirements_unpinned.txt" \
    "${upgrades[@]}"

# tests: installed on top of the app's packages, so it must agree with their pins
uv pip compile requirements/requirements_test_unpinned.txt \
    -o requirements/requirements_test.txt \
    --constraint requirements/requirements.txt \
    --python-version "$python_version" \
    --custom-compile-command "uv pip compile requirements/requirements_test_unpinned.txt" \
    "${upgrades[@]}"
