#!/usr/bin/env bash
set +e
python3 -m scripts.governance.session_evidence.validate
result=$?
if [ "$result" -eq 0 ]; then
  echo "validation_result=success" >> "$GITHUB_OUTPUT"
else
  echo "validation_result=failure" >> "$GITHUB_OUTPUT"
fi
exit "$result"
