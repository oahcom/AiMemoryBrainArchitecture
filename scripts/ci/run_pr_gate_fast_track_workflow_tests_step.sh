#!/usr/bin/env bash
set -euo pipefail
python3 -m unittest tests.ci.fast_track.test_fast_track_workflows tests.ci.fast_track.test_owner_ack_workflow -v
