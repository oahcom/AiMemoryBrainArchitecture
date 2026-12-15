#!/usr/bin/env bash
set -euo pipefail
venv="${RUNNER_TEMP:-/tmp}/gates-venv"
req=08-bmcp-protocol/tests/conformance/provider_outcome/requirements.txt
python3 -m venv --clear "$venv"
"$venv/bin/python" -m pip install --quiet --disable-pip-version-check -r "$req"
echo "$venv/bin" >> "$GITHUB_PATH"
echo "using venv at $venv"
