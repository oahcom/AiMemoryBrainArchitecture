#!/usr/bin/env bash
set -euo pipefail
# Audit the workflow hardened by this PR; unrelated workflow lint debt must not mask this required gate.
tgz="${RUNNER_TEMP}/actionlint.tar.gz"
curl -fsSL https://github.com/rhysd/actionlint/releases/download/v1.7.12/actionlint_1.7.12_linux_amd64.tar.gz -o "$tgz"
echo "8aca8db96f1b94770f1b0d72b6dddcb1ebb8123cb3712530b08cc387b349a3d8  $tgz" | sha256sum -c - && tar -xzf "$tgz" -C "${RUNNER_TEMP}" actionlint && "${RUNNER_TEMP}/actionlint" -color .github/workflows/pr-gate.yml
