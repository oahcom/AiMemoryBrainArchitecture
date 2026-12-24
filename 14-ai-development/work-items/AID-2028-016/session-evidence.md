# Session Evidence — AID-2028-016 (1-to-1 Retroactive Attestation for PR #4137)

## 1. Attestation Target & Ancestor Verification
- **Work Item ID**: `AID-2028-016` (atomically claimed via `refs/heads/aid-claims/AID-2028-016`, claim commit `d7632db249b726728078ea85d91e5ce0ac1a3f30`, principal `oahcom0831-design`).
- **Target Base Branch**: `release/2026-12-24` (`origin/release/2026-12-24` at `81d153b22d43034e55087f00f80ad48ca900e475`).
- **Attested Historical PR**: `#4137` (`ci(reference-model): wire 06-memory-context/reference-model tests into ci-docs-protocol-hygiene PR gate (Refs #4109)`).
- **Attested Commit (40-char SHA)**: `457d9d2e0b8218f6eb2399a06ec7405c837bf42b` (merged into `release/2026-12-14` on `2026-12-13T19:44:57Z` by `oahcom0831-design`).
- **Related Issue / Unit**: `#4109` (verified `is_pr: false`, `unit:issue:4109,4135`, unblocking sibling `#4232` `30b04f30f186`).
- **Prior Attestation Check**: `git log origin/release/2026-12-24 --grep="Aimba-Attests-Commit: 457d9d2e0b82"` returned 0 matches.
- **Ancestor Check**: `git merge-base --is-ancestor 457d9d2e0b8218f6eb2399a06ec7405c837bf42b origin/release/2026-12-24` exited `0`.
- **Main Replay Check**: `git merge-tree --write-tree --merge-base=457d9d2e0b8218f6eb2399a06ec7405c837bf42b^1 origin/main 457d9d2e0b8218f6eb2399a06ec7405c837bf42b` exited `1` (`CONFLICT (content): Merge conflict in .github/workflows/pr-gate.yml`; `.github/workflows/ci-docs-protocol-hygiene.yml` auto-merged cleanly). Conflict root cause verified: commit `3a438e252` (`#4701`) externalized `pr-gate.yml` Segments 4–6 inline commands into `scripts/ci/run_gov_doc_001_step.sh`, which already preserves `g_applied_reference_model` on both `origin/main` (`L19`) and `origin/release/2026-12-24` (`L21`).

## 2. Engineering Audit Findings of PR #4137 (`457d9d2e0b8218f6eb2399a06ec7405c837bf42b`)
Inspected the complete diff of `457d9d2e0b8218f6eb2399a06ec7405c837bf42b` (6 files changed, +221/-0):
- `.github/workflows/ci-docs-protocol-hygiene.yml` (+1: wired `run_check "g_applied_reference_model" python3 -m unittest discover -s 06-memory-context/reference-model -p "test_*.py" -v`)
- `.github/workflows/pr-gate.yml` (+1: wired `run_check "g_applied_reference_model" python3 -m unittest discover -s 06-memory-context/reference-model -p "test_*.py" -v` into hard-gate `seg_gov_doc_001`)
- `14-ai-development/work-items/AID-2027-1292/{manifest.yaml,prompt-v1.md,session-evidence.md}` (+218)
- `14-ai-development/work-items/INDEX.md` (+1)

Verified findings:
1. **Live gate preservation on both branches**: Verified `g_applied_reference_model` is active on both `origin/main` (`.github/workflows/ci-docs-protocol-hygiene.yml:99`, `scripts/ci/run_gov_doc_001_step.sh:19`) and `origin/release/2026-12-24` (`.github/workflows/ci-docs-protocol-hygiene.yml:99`, `scripts/ci/run_gov_doc_001_step.sh:21`).
2. **Live reference-model test execution**: Executed `python3 -m unittest discover -s 06-memory-context/reference-model -p "test_*.py" -v` on `origin/release/2026-12-24`; all 47 tests passed (`Ran 47 tests in 0.129s`, `OK`).
3. **Standalone `merge-tree` conflict explanation**: The conflict on `.github/workflows/pr-gate.yml` (exit `1`, tree `f64792edab42abdc2191635ae3686b69aeef799f`) is strictly due to the later refactor in `3a438e252` (`#4701`) moving inline `pr-gate.yml` steps into `scripts/ci/run_gov_doc_001_step.sh` — not a semantic defect or lost gate.
4. **Scope & blast radius**: Pure CI wiring and work-item registration (zero `crates/**` changes, zero new workflow files, preserves 15-workflow PR compression ceiling, zero weakening of fail-closed checks); non-overlapping with open PRs #4722, #4749, #4750, #4751, and #4752.

## 3. Machine-Parseable Attestation Markers

Aimba-Attests-Commit: 457d9d2e0b8218f6eb2399a06ec7405c837bf42b
<!-- aimba-attests-commit: 457d9d2e0b8218f6eb2399a06ec7405c837bf42b -->
<!-- aimba-retroactive-attestation: {"version":1,"attested_commits":["457d9d2e0b8218f6eb2399a06ec7405c837bf42b"],"reason":"1-to-1 retroactive attestation for historical ancestor PR #4137 on release/2026-12-24"} -->
