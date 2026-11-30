---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-435/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authoring record. Implementing session identity remains NOT_RECORDED. The exact prompt snapshot is preserved and pinned by SHA-256 and Git blob SHA. The corrected AID-2026-435 tree, its CI results, independent review, Owner acceptance and merge are not yet verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "AI-assisted authoring record for AID-2026-435, concerning the historical Prompt-to-commit trace ratchet fixture."
    canonical_scope_id: "ai-development/aid-2026-435-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-435"
      - "Prompt-to-commit trace"
      - "historical ratchet fixture"
      - "Issue #265"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-435 Session Evidence

## Session role

This record describes the authoring activity for AID-2026-435.

The requested change is limited to correcting the historical Prompt-to-commit
trace ratchet self-test expectation in `.github/workflows/gates.yml`.

The production checker, ratchet semantics, committed baseline and nested
prompt evidence validation are not to be changed.

## Actual AI input

The task input and supplied repository facts identify:

- Repository: `oahcom/AiMemoryBrainArchitecture`.
- Work item: `AID-2026-435`.
- Pull request: `#1724`.
- Implementation branch: `fix/prompt-trace-historical-ratchet-fixture`.
- Base branch: `main`.
- Base commit: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`.
- Historical regression head: `bdb4b0d4`.
- Historical regression base: `460f437e`.
- Historical findings:
  - `RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch`
  - `RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch`
- The historical fixture must assert exactly those two findings and reject
  any additional or changed `RATCHET` output.
- The historical fixture must continue asserting the absence of
  `NEW_NON_TRACEABLE` for AID-2026-265 and AID-2026-291.
- The production checker and its ratchet behavior must remain unchanged.
- Related Issue: #265.
- The original executed prompt snapshot is stored at
  `14-ai-development/work-items/AID-2026-435/prompt-v1.md`.
- Snapshot SHA-256:
  `fe9fb27c7c7a84be00f285aa8e88f3b5e3a430c1bcccf1d48ae5295e71a2f7ac`.
- Snapshot byte count: `3593`.
- Snapshot Git blob SHA:
  `e36b17c050a8b28c1746cfcdb4a9f956f54904cd`.

The prompt snapshot is retained byte-for-byte. Its provenance is
`NOT_VERIFIED`; the digest, byte count and Git blob identity are recorded
as content pins, not as proof of a platform session identity.

## Implementing session identity

implementing_ai_session: NOT_RECORDED

The implementing-session UUID is not available as a verifiable fact in this
record. No UUID is inferred from the account, conversation title, timestamp,
or another work item.

The session identity state is therefore `NOT_RECORDED`, not a fabricated
UUID and not a UUID copied from an unrelated session.

## Issue reference

Issue #265 is a historical related Issue.

Its Session Evidence declaration preserves the historical policy treatment.
The PR body must declare:

- Related Issue: #265
- Issue AI-assisted work: `LEGACY_UNDECLARED`
- Evidence refs for this Issue: `N/A`

This record does not retroactively assert that Issue #265 contained an
AI-assisted-work declaration.

## AI-visible output

The AI-visible authored output for this work item consists of:

1. `.github/workflows/gates.yml`
   - Correct the historical Prompt-to-commit trace ratchet self-test.
   - Keep `REGRESSION_HEAD=bdb4b0d4` and `REGRESSION_BASE=460f437e`.
   - Require the historical checker invocation to return exit code `1`.
   - Require exactly the two known `NEW_FINDINGS` lines for AID-2026-101
     and AID-2026-102.
   - Reject any missing, changed, or additional `RATCHET` line.
   - Preserve the assertions that AID-2026-265 and AID-2026-291 do not
     produce `NEW_NON_TRACEABLE`.
2. `14-ai-development/work-items/AID-2026-435/manifest.yaml`
   - Declare the work item as AID-2026-435.
   - Pin the prompt snapshot using its SHA-256 and Git blob SHA.
   - Declare `prompt_commit_trace_initial_registration: true` so the
     checker's narrowly scoped initial-registration exception can verify
     the immutable prompt blob without claiming implementation traceability.
   - Keep `implementing_ai_session: NOT_RECORDED`.
3. `14-ai-development/work-items/AID-2026-435/prompt-v1.md`
   - Preserve the original 3593-byte executed prompt snapshot.
4. `14-ai-development/work-items/AID-2026-435/session-evidence.md`
   - Record the task input, AI-visible output, session identity state,
     Issue #265 treatment, prompt snapshot pins and execution boundary.
5. `14-ai-development/work-items/INDEX.md`
   - Replace the AID-2026-431 existence row with the AID-2026-435 row.

The production checker, production ratchet implementation and committed
prompt-to-commit trace baseline are not part of the intended change.

## Session evidence fields

| Field | Recorded value |
|---|---|
| `role` | `authoring` |
| `issue_refs` | `["#265"]` |
| `implementing_ai_session` | `NOT_RECORDED` |
| `executed_prompt_snapshot_file` | `14-ai-development/work-items/AID-2026-435/prompt-v1.md` |
| `executed_prompt_sha256` | `fe9fb27c7c7a84be00f285aa8e88f3b5e3a430c1bcccf1d48ae5295e71a2f7ac` |
| `executed_prompt_bytes` | `3593` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_RECORDED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-435/session-evidence.md` |

The prompt content is pinned independently by its SHA-256 and Git blob SHA.
Those pins do not change the implementing session identity from
`NOT_RECORDED`.

## Technical disposition

The prompt-to-commit trace checker permits a newly introduced `NO_TRACE`
work item to pass the initial-registration admission only when all of the
following are true:

- `prompt_commit_trace_initial_registration` is exactly `true`.
- `prompt_file` is exactly the sibling `prompt-v1.md` path.
- `prompt_file_blob_sha` is a valid Git blob SHA and resolves to a blob.
- The blob's SHA-256 matches `prompt_sha256`.
- The prompt file at the audited HEAD has exactly the same bytes as the
  pinned blob.
- No real prompt commit pin, implementation commit, or merge commit is
  declared.
- The audit findings are exactly `["commit_absent"]`.

This initial-registration exception does not claim `TRACEABLE` status and
does not excuse an unverified or mismatched prompt. It admits only the
new work item's initial state with a verified immutable prompt pin.

No baseline entry is required or proposed for AID-2026-435. The work item
is new relative to the comparison base, and the checker itself decides
whether its initial-registration evidence is eligible.

## Execution boundary

Facts reported for the pre-migration PR #1724 tree:

- Branch: `fix/prompt-trace-historical-ratchet-fixture`.
- Reported head: `c4e12d1bb`.
- The historical fixture was locally reported to return `rc=1` and emit
  exactly the two expected `RATCHET` lines.
- CI reported three failures: Work item ID claim, Session Evidence
  section validation, and Prompt-to-commit trace `NEW_FINDINGS:NO_TRACE`.

Claim facts for the replacement work item:

- Claim result: `CLAIMED`.
- Work item ID: `AID-2026-435`.
- Claim ref: `refs/heads/aid-claims/AID-2026-435`.
- Claim commit: `b84560b21c0fcd895c8bb9ef2b68091f8d7b576a`.
- Claim created at: `2026-11-30T05:04:13Z`.
- Claim expires at: `2026-12-14T05:04:13Z`.

The corrected AID-2026-435 files and INDEX row have not yet been verified
by a new CI run. The prior PR #1724 CI failures are not represented as
passing results.

At this point:

- Implementing AI session UUID: NOT_RECORDED.
- Corrected AID-2026-435 tree verification: NOT_RUN.
- Corrected Session Evidence gate: NOT_RUN.
- Corrected Work Item ID claim gate: NOT_RUN.
- Corrected Prompt-to-commit trace ratchet gate: NOT_RUN.
- Independent exact-Head review: NOT_ASSIGNED.
- Owner acceptance: NOT_ASSIGNED.
- Merge: NOT_RECORDED.

This record does not claim that the corrected work item has passed CI,
been independently reviewed, accepted by the Owner, or merged.
