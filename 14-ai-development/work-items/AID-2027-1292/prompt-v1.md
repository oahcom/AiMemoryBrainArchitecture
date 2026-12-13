# Task Prompt — AID-2027-1292 (Issue #4109 C-06 Reference-Model PR Gate)

Wire `06-memory-context/reference-model/test_context_delta_retention_contract.py` (and the `06-memory-context/reference-model/test_*.py` reference-model suite) into an existing mandatory PR gate workflow on `release/2026-12-13` to resolve item C-06 tracked under Issue #4109.

## Requirements

1. Inspect Issue #4109 item C-06 and the active 15-workflow compressed PR gate topology on `origin/release/2026-12-13` (`.github/workflows/ci-docs-protocol-hygiene.yml` and `scripts/ci/check_test_reachability.py`).
2. Wire `06-memory-context/reference-model/test_*.py` (covering `test_context_delta_retention_contract.py`, `test_g_applied_ledger.py`, and `test_g_context_model.py`) into `.github/workflows/ci-docs-protocol-hygiene.yml` without adding a new workflow (preserving the 15-workflow PR compression ceiling) and with zero changes to `crates/**`.
3. Register a collision-free Work Item (`AID-2027-1292`) with `manifest.yaml`, `prompt-v1.md`, `session-evidence.md`, and `14-ai-development/work-items/INDEX.md` entry, backed by an atomic claim ref.
4. Run all relevant local gates (reference-model unittest suite, `check_test_reachability.py`, work-item manifest/registry/placeholder/blob-pin/base-pointer checks, `check_prompt_commit_trace.py`, `check_repository_hygiene.py`, and workflow YAML syntax validation) to 100% PASS.
5. Open a PR targeting `release/2026-12-13` with complete `Session Evidence` and `Work item and traceability` sections referencing `Refs #4109` (not `Closes #4109`).
