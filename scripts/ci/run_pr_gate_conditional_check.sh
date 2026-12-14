#!/usr/bin/env bash
set -uo pipefail
mode="${1:?mode required: cm18_03 | protection}"
source scripts/ci/ci_segment_lib.sh

if [ "$mode" = "cm18_03" ]; then
  init_segment "CM18-03 contract"
  should_run=0
  if [ "$EVENT_NAME" = "workflow_dispatch" ]; then
    should_run=1
  elif [ -n "$DIFF_BASE" ] && git cat-file -e "${DIFF_BASE}^{commit}" 2>/dev/null; then
    while IFS= read -r changed_path; do
      case "$changed_path" in
        04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|docs/en/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|docs/zh-CN/04-memory-compiler/extraction-modality-isolation-and-deterministic-routing-contract.md|scripts/ci/check_cm18_03_contract.py|scripts/ci/test_check_cm18_03_contract.py|.github/workflows/cm18-03-contract.yml|.github/workflows/pr-gate.yml)
          should_run=1
          break
          ;;
      esac
    done < <(git diff --name-only "$DIFF_BASE" HEAD)
  fi
  if [ "$should_run" -eq 0 ]; then
    echo "SKIPPED(no-matching-paths): CM18-03 contract checks"
    exit 0
  fi
  run_check "check_cm18_03_contract" python3 scripts/ci/check_cm18_03_contract.py
  run_check "test_check_cm18_03_contract" python3 -m unittest discover -s scripts/ci -p "test_check_cm18_03_contract.py" -v
  finish_segment
elif [ "$mode" = "protection" ]; then
  init_segment "Protection change records"
  should_run=0
  if [ "$EVENT_NAME" = "workflow_dispatch" ] || [ "$EVENT_NAME" = "merge_group" ] || [ "$EVENT_NAME" = "push" ]; then
    should_run=1
  elif [ -n "$DIFF_BASE" ] && git cat-file -e "${DIFF_BASE}^{commit}" 2>/dev/null; then
    while IFS= read -r changed_path; do
      case "$changed_path" in
        14-ai-development/governance/protection-change-records/*|scripts/governance/check_protection_change_records.py|tests/test_check_protection_change_records.py|.github/workflows/protection-change-records.yml|.github/workflows/pr-gate.yml)
          should_run=1
          break
          ;;
      esac
    done < <(git diff --name-only "$DIFF_BASE" HEAD)
  fi
  if [ "$should_run" -eq 0 ]; then
    echo "SKIPPED(no-matching-paths): Protection change records"
    exit 0
  fi
  run_check "test_check_protection_change_records" python3 -m unittest -v tests/test_check_protection_change_records.py
  run_check "check_protection_change_records" python3 scripts/governance/check_protection_change_records.py
  finish_segment
else
  echo "::error::Unknown conditional check mode: $mode"
  exit 2
fi
