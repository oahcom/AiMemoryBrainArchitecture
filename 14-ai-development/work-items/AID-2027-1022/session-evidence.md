---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1022/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Records 1-to-1 Work Item AID-2027-1022 registration and provenance closure for replacement PR #3955 (Closes #3951); not Owner ratification or independent acceptance."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Informative worker-session provenance for replacement PR #3955 (Closes #3951) and AID-2027-1022."
    canonical_scope_id: "ai-development/AID-2027-1022-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "pr-3955"
      - "issue-3951"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item

AID-2027-1022 — fix(governance): restore v1 immutable prompts to v2 and split oversized gate scripts (PR `#3955`, Closes `#3951`, superseding `#3952`).

## Session role / use case

AI-assisted replacement PR authoring and 1-to-1 Work Item provenance registration for PR `#3955` (`fix/issue-3951-pr3945-r1-compliance-v2`) aligned to current target `origin/release/2026-12-15` (`7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22`; historical baselines: `release/2026-12-12` origin `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`, prior sync `release/2026-12-14` `df3c79e317923c0870084dc8c824b2e7fabfb4f9`, prior `release/2026-12-15` `bd810fd3479630267794851d5e385159af0958ad`), delivering 22 PR paths (25 total files with 3 Work Item files) from superseded PR `#3952` and claiming `AID-2027-1022` atomically via `scripts/ci/claim_work_item.py`. This record does not claim independent review, Owner ratification, or `AIMBA_REVIEW_EVIDENCE`.

## Session identity

implementing_ai_session: ed325ce5-a06d-49a4-820f-8ceacf93a7bf

- `session_reference_status`: `RECORDED`.

## Actual AI input

The exact prompt is archived verbatim in `14-ai-development/work-items/AID-2027-1022/prompt-v1.md` (SHA-256 `980b3cd90a3d34d051a6d0c57e9ed75e45db9903c8fb9aedec7f9f8c3e1b0786`, 472 bytes).

## AI-visible output

- Historical baselines: `release/2026-12-12` origin (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`) and prior sync `release/2026-12-14` (`df3c79e317923c0870084dc8c824b2e7fabfb4f9`).
- Current target release branch: `release/2026-12-15` @ `base_commit_sha` `7d4ee2858abd2d9f1c398e83dd43671a5d0fdb22`.
- Delivered 22 PR path(s):
  - `.github/workflows/repository-hygiene.yml` (blob `a9a55fa48a58c2ce89e4ed20433ca90da2c8c4c3`)
  - `00-governance/architecture-document-management-policy.md`
  - `00-governance/document-scope-registry.yaml`
  - `14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.en.md`
  - `14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.zh-CN.md`
  - `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.en.md`
  - `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.zh-CN.md`
  - `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v2.en.md`
  - `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v2.zh-CN.md`
  - `scripts/check_document_management.py`
  - `scripts/ci/run_gov_doc_001_step.sh` (blob `c9b081c4c52879890fa4f27994da392691a5bfca`)
  - `scripts/document_management/__init__.py`
  - `scripts/document_management/_facade.py`
  - `scripts/document_management/collection.py`
  - `scripts/document_management/constants.py`
  - `scripts/document_management/relations.py`
  - `scripts/document_management/schema_check.py`
  - `scripts/document_management/scope_registry.py`
  - `scripts/document_management/yaml_parser.py`
  - `scripts/test_check_bilingual_docs.py`
  - `scripts/test_doc_mgmt_archive_dm14.py`
  - `scripts/test_document_management_facade.py` (blob `1c7239fd0f25d91bfdda408871984ea7e4195606`)
- Claimed `AID-2027-1022` atomically via `scripts/ci/claim_work_item.py` (`refs/heads/aid-claims/AID-2027-1022` + `origin/work-item-claims` projection bound to PR `#3955`).
- Preserved strict boundary: 0 changes to `crates/**` and `14-ai-development/work-items/INDEX.md`.

## Verification boundary

This Work Item covers the 22 PR path(s) and the 3 `AID-2027-1022` Work Item files (25 files total). It does not modify `crates/**` or `14-ai-development/work-items/INDEX.md`.

## Acceptance and authority

Informative provenance record only. Does not constitute Product Owner or Architecture Governance approval, independent review, or merge authorization.

## Final disposition

- Effective timestamp: 2026-12-11T17:20:00Z
- Related issue(s): #3951
- Disposition: IMPLEMENTED for PR `#3955` (superseding `#3952`) and `AID-2027-1022` registration.
- Reviewer identity: `NOT_ASSIGNED`.
- Owner approval: `NOT_RECORDED`.

### R1 Governance P1-01 / P1-02 / P1-03 Remediation Note (2026-12-12)

- P1-02: Added `scripts/test_document_management_facade.py` (blob `e90fa62fec9164a63f6a906e5911abee72a55371`) to `manifest.yaml` (`scope.in_scope`, `documentation`, `implementation.files_changed`) and `session-evidence.md` (27 PR paths + 3 Work Item files = 30 files total, including `.github/workflows/repository-hygiene.yml` test-reachability wiring).
- P1-03: Aligned `base_commit_sha` to `origin/release/2026-12-12` HEAD `f94672bc821368861de3e97bbacef293c9b67efd` while preserving historical origin note (`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`); `prompt-v1.md` left byte-identical.

### R1/R2 P1 & P2-01 / P2-02 Remediation Note (2026-12-14)

- P1: Hardened `scripts/document_management/scope_registry.py` (`prompt_snapshot_members()` and `check_categorized_scopes()`) to fail closed with explicit validation errors and unconditional pinned blob SHA verification whenever `prompt-snapshot` is missing or invalid while pinned prompt snapshots exist in the repository; added `test_missing_prompt_snapshot_scope_fails_closed` in `scripts/test_doc_mgmt_archive_dm14.py`.
- P2-01 / P2-02 (updated on `release/2026-12-15`): The GOV-DOC-001 step wiring previously in `.github/workflows/pr-gate.yml` is factored into `scripts/ci/run_gov_doc_001_step.sh` (blob `3e85e7a58a196f391c3f4d462aac97bcea5408c3`) on `release/2026-12-15`, leaving `.github/workflows/pr-gate.yml` unchanged in PR `#3955`; aligned `manifest.yaml` (`scope.in_scope`, `documentation`, `implementation.files_changed`) and `session-evidence.md` to declare `scripts/ci/run_gov_doc_001_step.sh` instead of `.github/workflows/pr-gate.yml` (29 PR paths + 3 Work Item files = 32 files total), synced `.github/workflows/repository-hygiene.yml` blob SHA (`52e11b64682a1a9dce1ef7321dc1b4510096e4aa`), and preserved base provenance.

## Follow-up governance correction — consolidated 3-Job PR Gate

On 2026-12-14, the bilingual OpenCode Agent Guardrails were corrected to match the authoritative Gemini L0 Orchestrator Contract v2 (EN/ZH-CN, §2, lines 79–81) and the consolidated 3-Job PR Gate established by PRs #4139/#4141. The previous guardrails incorrectly described six independent required checks and named `rust-workspace-test`, `rt-gates`, and `crate-layering` as separate admission blockers. The corrected required admission-blocking contexts are exactly `GOV-DOC-001 structural checks`, `BMCP conformance suite (hard gate)`, and `Test reachability`; only these three contexts block admission. Both language versions now use the same three-context rule. No `docs/en/` or `docs/zh-CN/` mirror exists for these canonical guardrail files, and no Source revision header/pointer targeting them was found. The immutable `prompt-v1.md` was not modified.

### R2 Force-Push Rewind & Inventory Remediation Note (2026-12-14)

- Hardened `scripts/bilingual_docs/git_history.py::_is_verified_empty_push_range()` to verify `git merge-base --is-ancestor base_commit head_commit` so force-push rewinds and diverged rewrites fail closed (`NOT_APPLICABLE`, exit 2) instead of bypassing incremental bilingual checks.
- Added negative regression test `test_push_force_rewind_fails_closed_not_applicable` in `scripts/test_check_bilingual_docs.py` and registered `scripts/test_check_bilingual_docs.py` across `manifest.yaml` (`scope.in_scope`, `documentation`, `implementation.files_changed`) and `session-evidence.md` (29 PR paths + 3 Work Item files = 32 files total). The immutable `prompt-v1.md` was not modified.

### R1 Manifest & Evidence Alignment Note (2026-12-15)

- P1-01: Removed the 6 duplicate `relationship: design` keys inside the `session-evidence.md` mapping in `manifest.yaml` so strict unique-key YAML parsing passes cleanly.
- P2-01: Aligned `manifest.yaml` and `session-evidence.md` to the exact 25-file diff against `origin/release/2026-12-15` (22 PR paths + 3 Work Item files), removing `scripts/check_bilingual_docs.py` and the 6 `scripts/bilingual_docs/*` entries no longer in diff, and refreshed evidence blob SHAs to current branch blobs (`.github/workflows/repository-hygiene.yml` `a9a55fa48a58c2ce89e4ed20433ca90da2c8c4c3`, `scripts/ci/run_gov_doc_001_step.sh` `c9b081c4c52879890fa4f27994da392691a5bfca`, `scripts/test_document_management_facade.py` `1c7239fd0f25d91bfdda408871984ea7e4195606`). The immutable `prompt-v1.md` was not modified.
### Batch 296 Contract-Status & Provenance Alignment Note (2026-12-15)

- Aligned `14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v2.{en,zh-CN}.md` status headers to `Operational Usage Status: ACTIVE` (`usage_status: Active` per `GOV-DOC-002 §4.3.1`, operationally superseding immutable historical `v1` `prompt-snapshot.baseline`) + `Approval Status: Under-Review`, and clarified `14-ai-development/OPENCODE-AGENT-GUARDRAILS-001.{en,zh-CN}.md` §3 Required Reading so no `ACTIVE` document points to a non-superseding draft or obsolete `target base: main` rule.
- Aligned `14-ai-development/work-items/AID-2027-1022/manifest.yaml` `scope.objective` and `implementation.summary` to reflect that `check_bilingual_docs.py` modularization already landed on base while this PR modularizes `check_document_management.py`; kept `implementation.status: IMPLEMENTED` (schema-required enum) and left immutable `prompt-v1.md` and `v1.{en,zh-CN}.md` snapshots untouched.
