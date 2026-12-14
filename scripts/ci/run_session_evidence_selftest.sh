#!/usr/bin/env bash
set -euo pipefail

if [ -d _trusted_base/tests/session_evidence ]; then
  (cd _trusted_base && python3 -m unittest discover -s tests/session_evidence -p "test_*.py")
else
  echo "AI-SESSION-EVIDENCE: NOT_APPLICABLE (base tree has no tests/session_evidence)"
fi

if [ -d tests/session_evidence ]; then
  python3 -m unittest discover -s tests/session_evidence -p "test_*.py"
else
  echo "AI-SESSION-EVIDENCE: NOT_APPLICABLE (PR head tree has no tests/session_evidence)"
fi

if [ -d tests/merge_group ]; then
  python3 -m unittest discover -s tests/merge_group -p "test_*.py" -v
else
  echo "::error::PR head lacks tests/merge_group"
  exit 1
fi
