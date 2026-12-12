# Prompt Snapshot — AID-2027-1145 (#1737)

Root-cause fix orphan Issue `#1737` on `release/2026-12-12`:
- Read `#1737` and `14-ai-development/work-items/AID-2026-426/manifest.yaml` (L145-150) plus `session-evidence.md`.
- Distinguish configured `merge_group` workflow triggers (4 workflows at audit target `786e2af1d1c6e55f0250ccbf835e429aa578243f`; 14 workflows on `release/2026-12-12` at `5dc2358506d339af4348ec078835591c019f7818`) from observed workflow executions.
- Record a reproducible GitHub Actions API query and observation window (`2026-12-12T00:18:23Z`, `total_count: 0`) for the zero-run statement.
- Clarify `NOT_APPLICABLE_ENVIRONMENT` as an execution/environment limitation (merge queue not enabled), not proof that no workflow wiring exists.
- Ensure `manifest.yaml` and `session-evidence.md` agree.
- Run targeted local manifest/hygiene checks; do not modify `crates/**`.
