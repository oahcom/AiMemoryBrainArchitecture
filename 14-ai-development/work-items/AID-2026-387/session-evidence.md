---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-387/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Session Evidence structure is aligned to the repository validator; exact-head validation is pending."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Implementation-session identity, actual input/output provenance, and validation record for AID-2026-387."
    canonical_scope_id: "ai-development/aid-2026-387-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-387"
      - "aid-claims"
      - "tree occupancy"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

Implementation session for AID-2026-387: close the two defects that the first
round left open. First, the writer accepted an id that the authoritative tree
already owned, because it only asked whether a claim ref existed. Second, the
checker verified claim records without ever comparing them to the candidate
tree. The session moved the occupancy question into the writer's preflight and
made claim/tree consistency a two-directional checker invariant.

# Actual AI input

The session received the adjudication for the AID-2026-382 collision
(`reply-6b0b9c69-141420.md`, Q1 and Q2) and the task recorded in `prompt-v1.md`.
It received the current `origin/main` tree, in which
`14-ai-development/work-items/AID-2026-382/manifest.yaml` already declares
`AID-2026-382` with `scope.issue: "#1517"`, and the working branch, in which the
first round's writer, checker, schema, workflow, migration tool and 17 tests
already exist. It was asked for the writer preflight, the checker invariants, ten
new tests including the real accident, and a renumbered work-item record.

# AI-visible output

- `scripts/ci/claim_work_item_id.py`: `base_tree_entries`,
  `check_id_absent_from_tree`, `IdAlreadyPresentInTree`,
  `EXIT_ID_ALREADY_PRESENT_IN_TREE = 4`, wired between `resolve_base_commit`
  and `publish_candidate`, plus the exit-4 report line.
- `scripts/ci/check_work_item_claims.py`: `INDEX_PATH`, `manifest_map_at`,
  `changed_paths`, `added_index_ids`, invariants A/B/C and the
  `CLAIM_TREE_MISMATCH` verdict.
- `scripts/ci/test_claim_work_item_id.py`: `FakeApi` tree/blob endpoints with a
  `truncated` switch and ten new cases.
- `14-ai-development/work-items/AID-2026-387/`: manifest, evidence, session
  evidence and the prompt snapshot, plus the INDEX row.
- `scripts/ci/migrate_work_item_claims.py`: not this change. The branch first
  rewrote that path, then main merged PR #1537's own tool at the same path; the
  merge keeps main's version and this pull request no longer ships one.
- `14-ai-development/work-items/INDEX.md`: the duplicated AID-2026-382 row that
  this branch had added is removed; main's own row is untouched.

# Scope of this record

This record states what the session was asked and what it produced. It does not
assert that the evidence is authentic, complete, or produced by the model it
names; the session-evidence gate proves only that the declared files exist in the
candidate tree and that their bytes are unchanged. `implementing_ai_session` is
`NOT_RECORDED`.
