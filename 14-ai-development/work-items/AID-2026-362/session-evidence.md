---
work_item_id: AID-2026-362
role: "AI-assisted author-side implementation output; not coordinator execution or approval"
issue_refs:
  - "#1463"
implementing_ai_session: NOT_RECORDED
executed_prompt_snapshot_file: NOT_RECORDED
executed_prompt_sha256: NOT_VERIFIED
executed_prompt_bytes: NOT_VERIFIED
executed_prompt_provenance: NOT_VERIFIED
session_reference_status: NOT_VERIFIED
session_evidence_ref: "14-ai-development/work-items/AID-2026-362/session-evidence.md"
---

# Session role / use case

This record covers only the author-side output prepared for the proposed
AID-2026-362 migration associated with Issue #1463.

The work concerns the prompt digest declaration shapes recognized by
`scripts/ci/check_manifest_blob_pins.py` and the corresponding regression
tests in `scripts/ci/test_check_manifest_blob_pins.py`.

This record does not represent coordinator execution, repository-state
verification, CI execution, independent review, merge authorization, or
Owner acceptance.

# Actual AI input

The task was to prepare a narrowly scoped migration of the manifest blob-pin
checker so it recognizes top-level and historical prompt digest declarations
without reverting the current append-only ledger model.

The declared base is:

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `f0843a8f38a420883921cfda96b515204967f885`
- Related issue: `#1463`

The requested change scope is limited to:

- `scripts/ci/check_manifest_blob_pins.py`
- `scripts/ci/test_check_manifest_blob_pins.py`

No existing manifest is in scope for modification. The baseline
`scripts/ci/baselines/manifest-blob-pins.txt` is not in scope for modification
or expansion.

# AI-visible output

The author-side output describes checker and test changes intended to:

1. Recognize top-level `prompt_sha256` and `prompt_bytes`.
2. Preserve the current nested prompt declaration handling.
3. Recognize the historical pairs:
   - `prompt_sha256_v1` and `prompt_bytes_v1`
   - `prompt_original_payload_sha256` and
     `prompt_original_payload_bytes`
4. Resolve historical prompt content against the associated `prompt-v1.md`.
5. Fail closed on incomplete or mixed historical declaration pairs.
6. Treat a pair whose two values are both `NOT_VERIFIED` as unverified.
7. Keep historical-only mismatches out of the current ledger repin identity
   set.
8. Ignore prose such as `prompt_digest_correction` as a structured digest
   declaration.
9. Reject an unquoted numeric YAML scalar as a valid digest declaration.

This section records the author-side output only. It does not assert that the
coordinator has applied the complete output correctly or that the resulting
repository files have been read back.

# Nine session identity fields

| Field | Recorded value |
|---|---|
| `role` | AI-assisted author-side implementation output; not coordinator execution or approval |
| `issue_refs` | `["#1463"]` |
| `implementing_ai_session` | `NOT_RECORDED` |
| `executed_prompt_snapshot_file` | `NOT_RECORDED` |
| `executed_prompt_sha256` | `NOT_VERIFIED` |
| `executed_prompt_bytes` | `NOT_VERIFIED` |
| `executed_prompt_provenance` | `NOT_VERIFIED` |
| `session_reference_status` | `NOT_VERIFIED` |
| `session_evidence_ref` | `14-ai-development/work-items/AID-2026-362/session-evidence.md` |

No session UUID, platform session identifier, executed-prompt snapshot,
digest, byte count, or provenance is fabricated or inferred.

# Technical disposition

The intended migration is against the append-only ledger checker at the
declared base commit. It is not a restoration of the earlier checker model.

The implementation scope does not include:

- changes to existing work-item manifests;
- changes to the manifest blob-pin baseline;
- workflow or required-context changes;
- branch-protection or ruleset changes;
- unrelated ledger or checker migrations.

The test status is `NOT_RUN`. No test count, test pass, checker pass, ratchet
pass, or repository-hygiene pass is claimed.

If execution discovers new baseline findings, the baseline must not be
expanded merely to make the candidate pass. Such findings require separate
investigation and authorization.

# Scope and authorization boundary

This record covers author-side output for the two in-scope files only.

It does not authorize:

- modification of any existing manifest;
- modification of the baseline;
- expansion of the work-item scope;
- changes to workflow topology or required check contexts;
- merge or release;
- acceptance on behalf of the Owner.

The declared base commit is a reference point, not a claim that the
coordinator has verified the candidate branch against that commit.

# Execution boundary

The following activities have not occurred as part of the work represented
by this record:

- coordinator application and complete-file readback;
- local test execution;
- checker execution;
- baseline ratchet execution;
- repository-hygiene or traceability verification;
- GitHub Actions CI execution;
- independent review;
- merge;
- Owner acceptance.

This record does not claim CI passed.

This record does not claim independent review occurred or passed.

This record does not claim Owner acceptance.

The implementation test status remains `NOT_RUN` until the coordinator
executes the tests and records the actual command, exit status, and output.
