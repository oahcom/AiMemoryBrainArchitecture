#!/usr/bin/env bash
set -euo pipefail

if [ -f "_trusted_base/scripts/ci/fast_track/owner_ack_validator.py" ] && [ -f "_trusted_base/tests/ci/fast_track/test_owner_ack_validator.py" ]; then
  (
    cd _trusted_base
    python3 -m unittest \
      tests.ci.fast_track.test_path_owner_resolver \
      tests.ci.fast_track.test_owner_ack_validator \
      tests.ci.fast_track.test_owner_ack_validator_p1 \
      -v
    python3 -m scripts.ci.fast_track.owner_ack_validator \
      --repo "${GITHUB_REPOSITORY}" \
      --pr-number "${PR_NUMBER}" \
      --output-json "${RUNNER_TEMP}/fast_track_ack_verdict.v1.json" \
      --output-markdown "${RUNNER_TEMP}/fast_track_ack_status.md" \
      --post-comment
  )
else
  python3 -m unittest \
    tests.ci.fast_track.test_path_owner_resolver \
    tests.ci.fast_track.test_owner_ack_validator \
    tests.ci.fast_track.test_owner_ack_validator_p1 \
    -v
  echo "Bootstrap mode: owner_ack_validator.py not yet on base commit; live Owner ACK evaluation disabled per P1-7."
fi
