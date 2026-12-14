#!/usr/bin/env bash
# Consolidated setup helpers for the bmcp-conformance job in .github/workflows/pr-gate.yml.
set -euo pipefail

cmd_setup_py() {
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
}

cmd_setup_node() {
  command -v node >/dev/null || { echo "::error::node is not installed on this runner"; exit 1; }
  command -v npm  >/dev/null || { echo "::error::npm is not installed on this runner"; exit 1; }
  cd 08-bmcp-protocol/tests/conformance
  if node -e "require.resolve('canonicalize')" >/dev/null 2>&1; then
    echo "canonicalize already resolvable; skipping npm ci"
  else
    npm ci --no-audit --no-fund
  fi
}

case "${1:-}" in
  setup_py) cmd_setup_py ;;
  setup_node) cmd_setup_node ;;
  *) echo "::error::Unknown pr_gate_bmcp subcommand: ${1:-}" >&2; exit 2 ;;
esac
