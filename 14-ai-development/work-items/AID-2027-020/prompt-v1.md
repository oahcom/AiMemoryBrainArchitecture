---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: "Prompt snapshot for the M01 architecture-roadmap bilingual alignment and evidence-registration work."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-020 prompt v1 — M01 architecture roadmap bilingual alignment and evidence registration

## Objective

Resolve the two documentation and evidence-registration findings raised by the independent R1 review of PR #2855, frozen head `28d62748555564208fa6e861913781e022d3bfa0`, based on `40afc35eb83761aa0f64dac893198bb064542a49`.

## Scope

1. Preserve the existing English text and structure of `ARCHITECTURE_ROADMAP.md`.
2. Add a complete Chinese counterpart in the same file, after the English text, separated by `---`, with the heading `# 架构路线图（中文对照）`.
3. Translate sections §1–§8 in matching order and numbering. Preserve all stable technical identifiers, paths, AID identifiers, field names, enum values, and status tokens exactly.
4. Preserve the original meaning, authority boundaries, caveats, non-guarantees, milestone exit conditions, and status classifications. Do not introduce commitments or maturity claims absent from the English source.
5. Keep `bilingual_counterpart.source`, `bilingual_counterpart.en`, and `bilingual_counterpart.zh-CN` as `null`; no independent counterpart file is created.
6. Add an explicit bilingual-format statement near the beginning of `ARCHITECTURE_ROADMAP.md`, explaining that both language versions are in the same file and that the three counterpart metadata values remain `null`.
7. Create the three Work Item records under `14-ai-development/work-items/AID-2027-020/`: this prompt snapshot, `manifest.yaml`, and `session-evidence.md`.
8. Include the implementing session UUID `6b151123-6eb8-83ee-b093-185b1b5e8ce9` in the manifest and evidence record.
9. Record the reported verification commands and results without representing operator-reported output as a fresh execution by this worker.
10. Leave the prompt digest, byte count, and Git blob SHA as `__PENDING__` until the operator mechanically calculates and fills them.

## Boundaries

- Allowed paths: `ARCHITECTURE_ROADMAP.md`, `README.md`, and `14-ai-development/work-items/AID-2027-020/`.
- Do not create `ARCHITECTURE_ROADMAP.zh-CN.md` or any other new root-level counterpart.
- Do not modify `scripts/**`, `.github/**`, `00-governance/**`, `crates/**`, `benchmarks/**`, or files belonging to other work items or tracks.
- You may adjust only `lifecycle.approval.approval_applicability` and `lifecycle.modification_status` when explicitly permitted by Rule L1 and supported by the applicable change context.
- Do not change `authority.canonical_status`, `authority.normative_status`, or `lifecycle.approval.approved_version`.
- Do not alter historical approval records, including the recorded approver, decision date, approval scope, evidence references, or revocation history.
- Do not change architecture contracts, implementation behavior, CI rules, or test logic.
- Do not invent a bilingual counterpart path, approval, exception, hash, byte count, CI result, or test result.
- Do not claim that a documentation gate or Session Evidence Gate passed unless its actual output is available after the changes and required mechanical fields are filled.

## Acceptance criteria

1. English §1–§8 remains intact and in its original order.
2. Chinese §1–§8 follows the English text and matches its section numbering, structure, tables, status vocabulary, scope, and normative force.
3. Stable identifiers and paths are unchanged in both language versions.
4. The bilingual-format statement accurately describes the same-file bilingual layout and null counterpart metadata.
5. No separate Chinese roadmap file is created.
6. `manifest.yaml` contains `work_item_id: AID-2027-020`, the required base SHA, `tracking_issue: null`, the implementing session UUID, `session_reference_status: RECORDED`, the prompt path, and the three operator-fillable `__PENDING__` values.
7. The `session_evidence` entry uses `issue_refs: []`, not a non-empty inline list.
8. `session-evidence.md` contains the exact line `implementing_ai_session: 6b151123-6eb8-83ee-b093-185b1b5e8ce9` and records the reported commands and outputs accurately.
9. PR #2855 body contains the Work Item ID field, `Related issue(s): NONE`, the empty per-Issue mapping table with header and separator only, the same-file bilingual declaration, and the six-question review summary.
10. No implementation, production-readiness, or unverified CI claim is introduced.

## Verification boundary

The operator reported:
- `check_document_management.py --require-changed origin/main` → `PASS`.
- `check_bilingual_docs.py` with explicit BASE_SHA and HEAD_SHA → `PASS (2 changed paths inspected)`, `0 new gaps`.
- Session Evidence Gate → failed because the PR body lacked a Work Item ID field and no `AID-YYYY-NNN(N)` identifier appeared in its body.

These are operator-reported results. They must not be represented as freshly executed by this worker. The pending prompt metadata must be mechanically filled before claiming prompt-pin verification.
