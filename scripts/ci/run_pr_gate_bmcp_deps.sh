#!/usr/bin/env bash
set -euo pipefail
mode="${1:?mode required: python | node}"
if [ "$mode" = "python" ]; then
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
elif [ "$mode" = "node" ]; then
  command -v node >/dev/null || { echo "::error::node is not installed on this runner"; exit 1; }
  command -v npm  >/dev/null || { echo "::error::npm is not installed on this runner"; exit 1; }
  cd 08-bmcp-protocol/tests/conformance
  if node -e "require.resolve('canonicalize')" >/dev/null 2>&1; then
    echo "canonicalize already resolvable; skipping npm ci"
  else
    npm ci --no-audit --no-fund
  fi
else
  echo "::error::Unknown bmcp deps mode: $mode"
  exit 2
fi
