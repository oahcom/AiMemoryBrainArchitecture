# AID-2027-161 — Guard Rust Workflows and Crate-Topology Tests for #3043 Retirement (PR #3110)

## 1. Identity and Role
- Work Item ID: `AID-2027-161` | Issue: `#3043` (bounded Phase-2 workflow/test guard slice; `Refs #3043`) | PR: `#3110` (`CODE`, Risk: `UNASSESSED`)
- Prompt ID / Version: `AID-2027-161-PROMPT v1` | Owner: `NOT_ASSIGNED` | Session Role: Worker session (`release/2026-12-11` sync & compliant 3-piece bundle)

## 2. Objective and Baseline
- Objective: Preserve the 3 bounded workspace-absence guards in `.github/workflows/api-golden-refresh.yml`, `.github/workflows/bench.yml`, and `scripts/ci/test_roadmap_crate_topology.py`, sync PR `#3110` onto `release/2026-12-11`, and register `AID-2027-161`.
- Baseline: `oahcom/AiMemoryBrainArchitecture` | Branch: `arch/3043-stage2-workflow-topology-decouple` -> `release/2026-12-11` (`88ec0983d2d39b085fe346dda07566c610d26a84`).

## 3. Authority, Scope, and State of Knowledge
- Authority: Bounded to Issue `#3043` guard slice; no `crates/**`, `release_train*.py`, `INDEX.md`, or branch-protection edits; no self-approval or `--admin` merge.
- In Scope: `.github/workflows/api-golden-refresh.yml`, `.github/workflows/bench.yml`, `scripts/ci/test_roadmap_crate_topology.py`, `14-ai-development/work-items/AID-2027-161/{manifest.yaml,prompt-v1.md,session-evidence.md}`.
- Out of Scope: Modifying `crates/**`, `scripts/ci/release_train*.py`, `14-ai-development/work-items/INDEX.md`, or `main`; closing Issue `#3043` prematurely.
- State of Knowledge: DECIDED: Rust workspace retirement is tracked in `#3043`; CANDIDATE: workflow/test absence guards; OPEN/TO_VALIDATE: independent R1 review and remote CI on frozen HEAD SHA.

## 4. Required Steps and Constraints
1. Inspect PR `#3110` diff and sync cleanly onto `release/2026-12-11` (`88ec0983d2d39b085fe346dda07566c610d26a84`).
2. Plan and preserve the exact 3 guard files without expanding scope.
3. Update `AID-2027-161` (`prompt-v1.md`, `manifest.yaml`, `session-evidence.md`) with exact SHA-256, byte count, and Blob SHA.
4. Verify all local gates (`rc=0`) and `test_roadmap_crate_topology.py`, then report frozen commit/evidence.

## 5. Acceptance Criteria and Verification
- AC-1: `.github/workflows/{api-golden-refresh,bench}.yml` and `scripts/ci/test_roadmap_crate_topology.py` guard absent Cargo workspace without breaking active workspace assertions.
- AC-2: `AID-2027-161` claim ref + `manifest.yaml`/`prompt-v1.md`/`session-evidence.md` pass schema, placeholders, hygiene, bilingual, pointers, and line-endings gates (`rc=0`).
- Verification: `python3 -m unittest scripts/ci/test_roadmap_crate_topology.py`, `python3 scripts/ci/check_work_item_documentation_links.py --tree HEAD`, and 6/6 local CI gates (`net <= +495`).

## 6. Git Workflow and Stop / Escalation Conditions
- Git Workflow: Commit on `arch/3043-stage2-workflow-topology-decouple` targeting `release/2026-12-11`; PR body line 1 uses `Refs #3043` (not `Closes #3043`); hand off for independent review; never merge.
- Stop / Escalation: Stop immediately if `crates/**` or `INDEX.md` would be touched, if `AID-2027-161` claim conflicts, or if any local gate fails; escalate to repository Owner.

## 7. Evidence and Final Report Schema
- Deliver frozen commit SHA, `git diff --stat`, `prompt-v1.md` SHA-256/bytes/blob SHA, and exact command outcomes (`rc=0`) in `session-evidence.md` and final report.
