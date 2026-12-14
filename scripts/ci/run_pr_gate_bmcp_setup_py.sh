#!/usr/bin/env bash
set -euo pipefail
venv="${RUNNER_TEMP:-/tmp}/gates-venv"
req=08-bmcp-protocol/tests/conformance/provider_outcome/requirements.txt
if python3 -m venv --clear "$venv" \
   && "$venv/bin/python" -m pip install --quiet --disable-pip-version-check -r "$req"; then
  echo "$venv/bin" >> "$GITHUB_PATH"
  echo "using venv at $venv"
else
  echo "::warning::pinned dependency install failed; falling back to the system interpreter"
  python3 -c "import importlib.util as u, sys; m = [x for x in ('jsonschema', 'rfc8785', 'cryptography') if u.find_spec(x) is None]; sys.exit('system interpreter is missing: ' + ', '.join(m)) if m else print('system interpreter already satisfies the pinned imports')"
fi
