#!/usr/bin/env bash
set -euo pipefail
command -v node >/dev/null || { echo "::error::node is not installed on this runner"; exit 1; }
command -v npm  >/dev/null || { echo "::error::npm is not installed on this runner"; exit 1; }
cd 08-bmcp-protocol/tests/conformance
if node -e "require.resolve('canonicalize')" >/dev/null 2>&1; then
  echo "canonicalize already resolvable; skipping npm ci"
else
  npm ci --no-audit --no-fund
fi
