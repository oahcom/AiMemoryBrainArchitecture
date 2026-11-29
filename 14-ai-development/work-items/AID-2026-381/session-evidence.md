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
        - "14-ai-development/work-items/AID-2026-381/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Session identity and prompt provenance are not independently corroborated; the session was not recorded."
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
    canonical_scope: "Session role, actual input and AI-visible output for AID-2026-381."
    canonical_scope_id: "ai-development/aid-2026-381-session-provenance"
    canonical_scope_keywords:
      - "AID-2026-381"
      - "registry-migration"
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

# Session evidence — AID-2026-381

## Session identity

```yaml
role: IMPLEMENTER
issue_refs:
  - "#1464"
implementing_ai_session: NOT_RECORDED
executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-381/prompt-v1.md
executed_prompt_sha256: f0418255189558a4b1e44fe62fa8aedbc1e6a60e5d27b9e59373cb423377063b
executed_prompt_bytes: 9696
executed_prompt_provenance: NOT_VERIFIED
session_reference_status: NOT_RECORDED
session_evidence_ref: session-evidence.md
```

`implementing_ai_session` is `NOT_RECORDED`: the executing session's own
identifier was not captured, and a package or role label is not a session
identifier. Recording a label here would assert an identity that cannot be
resolved.

The prompt snapshot digest and byte count are the SHA-256 and byte length of the
committed `prompt-v1.md` bytes. They do not assert that the file is an
authenticated copy of the original transmission.

## Session role / use case

The session acted as the implementing session for AID-2026-381: a governance
change that re-pins the registry migration inventory to a specific commit,
extends the inventory to cover every manifest identity in that commit, and
removes four fixed-scale assertions from the read-only migration assessor.

The session's assigned scope was:

1. Establish, from the repository itself, the exact value and line of the
   `source_tree` pin and the assessor's validation of it.
2. Obtain an adjudication on the pin strategy and on the classification of the
   prompt-digest failures, rather than choosing either unilaterally.
3. Apply the adjudicated changes mechanically, re-run the dry run, and record
   the real output.

The session did not review or approve its own output, did not write any
registry record, and did not rewrite any pre-existing manifest.

## Actual AI input

The input was a task specification supplied by the delegating session. Its
material content:

- Repository `D:\code\AiMemoryBrainArchitecture`; work must happen in an
  isolated worktree based on `origin/main`, never in the main working tree.
- Observed failure: the assessor exits 4 with `inventory source_tree does not
  identify the selected source commit: efbdebfa != <current main>`.
- Observed successful run against the old pin: `items=140`, `field_cells=1680`,
  `prompt_sha256_pass=8`, `prompt_sha256_fail=69`,
  `{KNOWN: 846, UNCONFIRMED: 184, UNKNOWN: 650}`.
- Required: forensic location of the pin and of the validation logic, the
  comparison semantics behind the 8/69 split, and the first five failing
  samples with `aid / declared / actual`.
- Required: an adjudication on (a) the pin strategy and (b) whether the 69
  failures fall to `UNCONFIRMED` or `UNKNOWN` at migration time, with verbatim
  YAML and tool change text.
- Hard constraints: no force push, no rebase of pushed history, no merge, no
  change to other pull requests, no write anywhere under `00-governance/
  registry/`, and no rewrite of the 140 existing manifests.

The adjudication returned: keep an immutable full-SHA pin and accept that it
goes stale on the next merge; do not introduce a `current` sentinel and do not
create a second inventory; derive scale instead of asserting it; and keep every
prompt-digest failure as `UNCONFIRMED` because a declaration exists but is
unverified, which is a different state from no declaration at all.

## AI-visible output

The session produced, in the submitted tree:

1. `00-governance/registry-migration/inventory.yaml` — `source_tree` replaced by
   the full SHA of the enumerated tree; 35 entries added; 175 entries total.
2. `00-governance/registry-migration/policy.md` — pinned source tree and scope
   counts updated.
3. `00-governance/registry-migration/policy.zh-CN.md` — the same two lines.
4. `tools/migrate_work_item_registry.py` — `source_tree` must now be a full
   40-character SHA; the 140/139/1/1680 assertions removed.
5. `14-ai-development/work-items/AID-2026-381/manifest.yaml`, `evidence.md`,
   `session-evidence.md`, `prompt-v1.md`, and the `INDEX.md` row.

The session records that:

- `00-governance/registry/` was not created and no registry record was written.
- No pre-existing manifest was modified.
- The prompt-digest population was reported, not repaired: 14 pass and 83 fail
  after the re-pin, and no digest was recalculated or rewritten.
- Independent review and Owner acceptance were not obtained.
