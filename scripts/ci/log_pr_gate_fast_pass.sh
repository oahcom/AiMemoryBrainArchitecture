#!/usr/bin/env bash
set -euo pipefail
echo "FAST-PASS: ${FP_REASON} (p1=${FP_P1}, p2=${FP_P2}, tree=${FP_TREE})"
printf '### Clean Merge-Base Fast-Pass\n\n- **Reason**: %s\n- **Parent 1**: `%s`\n- **Parent 2**: `%s`\n- **Tree SHA**: `%s`\n' \
  "${FP_REASON}" "${FP_P1}" "${FP_P2}" "${FP_TREE}" >> "$GITHUB_STEP_SUMMARY"
