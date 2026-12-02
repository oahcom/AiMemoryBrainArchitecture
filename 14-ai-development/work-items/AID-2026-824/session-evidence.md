---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

Registration record for the forget-fence unit of the five-way split ruled by the
Owner (`reply-6b0ce1c9-112443.md`, Q1 = B). This unit is registered on the
delivery branch `feat/2026-12-01-authz-forget-fence-triple-rb` itself, after
merging `origin/main` into it. The platform recorded no AI session identity, so
the session identity is `NOT_RECORDED`.

## Actual AI input

The assignment actually delivered to this execution session is reproduced
verbatim in `prompt-v1.md` (task book, environment and scope constraints,
delivery steps, reporting requirement, plus the two appended constraints). The
ChatGPT-side original ruling request for the implementing branch remains
`NOT_AVAILABLE`. In short, the assignment was: take
`feat/2026-12-01-authz-forget-fence-triple-rb`, merge `origin/main` into it
(merge, never rebase, never force-push), confirm `AID-2026-824` is free, write
the manifest and this evidence file, render the INDEX row, open the pull request
and claim it with a create-only claim record bound to that pull request. Do not
merge the pull request.

## AI-visible output

One file changes (+693 / -2, one commit): `crates/memory-authorization/src/forget_fence.rs`.
It stops treating a fence snapshot as an anonymously scoped `(resource, state)`
pair and makes attribution explicit:

- `ForgetFenceSnapshot` remains the pre-migration two-part row. It carries no
  domain, so nothing about its owning scope is knowable from the row, and it is
  readable only for migration accounting.
- `ForgetFenceSnapshotV3` carries the policy-scope row: `resource`, `state` and
  the authoritative `PolicyDomain`. There is no separate issuer column, because
  the issuer is already a dimension of `PolicyDomain`; there is therefore no
  second column that could drift out of agreement with the domain.
- `SnapshotAttribution` states the outcome of a read instead of hiding it:
  `Determined(ForgetFenceSnapshotV3)` when the domain is known,
  `Unknown(ForgetFenceSnapshot)` when a legacy row was read back. The `Unknown`
  arm is not an invitation to guess.
- `ForgetFenceSnapshotStore::write` dual-writes: the policy-scope row plus a
  legacy shadow row for readers that have not migrated. A second write of the
  same resource with a different state makes the legacy row ambiguous, and an
  ambiguous row is never counted as an attributed shadow.
- `read` prefers the policy-scope row and falls back to the legacy row only as
  `Unknown`. `legacy_snapshot_count` and `unattributed_legacy_count` make the
  migration stock countable rather than inferred.
- `load_scope` refuses to answer when a single unattributed legacy row could
  belong to the requested domain, because that row could belong to any domain.
- `restore_scope` fails on unattributed legacy rows and marks the fence
  `snapshot_attribution_indeterminate`; while that mark is set, protected
  operations are refused rather than allowed against a partially known fence. A
  later attributed restore clears it.
- `encode`/`decode` keep legacy rows legacy on a round trip, and
  `clear_legacy_snapshots` exists for an offline backfill. The legacy read path
  is retired only through `legacy_read_retirement_gate`, which requires no legacy
  stock left, a passing recovery compatibility suite, and a separate Owner
  approval — the gate is a decision input, not an action this branch takes.

## Verification

Executed against the registration base `95ab1da93b`, the branch head after
`origin/main` `e02afb91de` was merged in (merge only, no rebase):

- `cargo test -p memory-authorization`: 158 passed, 0 failed — 151 unit
  (`src/lib.rs`), 5 integration (`tests/epoch_monotonic_authorization.rs`),
  2 doc.
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: exit 0,
  no diagnostics.
- `cargo fmt -p memory-authorization -- --check`: exit 0, no diff.
- `git diff --name-only origin/main HEAD`: the code diff is
  `crates/memory-authorization/src/forget_fence.rs` only; the remaining paths
  are this registration's `14-ai-development/work-items/AID-2026-824/` files and
  the single `INDEX.md` row.
- `git grep -n "EpochDomain\|IssuerRef" -- crates/memory-authorization`: no hits.

Two `origin/main` merges were needed while the branch was open (`5a7e9f969e`,
then `e02afb91de`). The code file merged textually clean both times; the only
conflict was `14-ai-development/work-items/INDEX.md`, resolved by taking
`origin/main`'s file and re-rendering it so it holds exactly one added
AID-2026-824 row.

## Claim provenance

The claim record for this unit was produced by a temporary copy of the original
`claim_work_item_id.py`, run in place of the checked-in script. The disclosure
below is recorded here because the claim is load-bearing for this work item and
the copy is not visible from the claim ref itself.

- The claim was executed by a temporary copy of the original
  `claim_work_item_id.py`.
- The only change in that copy is an added `Accept-Encoding: gzip` request
  header. It changes neither the logic, nor the record format, nor the
  generation procedure.
- `manifest.claim.created_via` already records that method truthfully, and the
  corresponding claim entered `main` with `5df3a0daba`.
- Shared statement: this is a transport-layer read adaptation, not a substitute
  implementation of the claim rule or of the record format. The proper fix is
  delivered by a separate CI-script pull request; the temporary shim must not be
  described as that fix.

## Executed prompt

The prompt that produced the implementing branch is not held by this
registration step: the ChatGPT-side original ruling request is
`NOT_AVAILABLE`.

What is held is the assignment actually delivered to this execution session,
reproduced verbatim in `prompt-v1.md` - the task book, its environment and
scope constraints, the delivery steps and the reporting requirement, plus the
two appended constraints (the AID-collision self-check and the Owner ruling)
copied without editing. Source of that file: the assignment actually delivered
to this subagent session. `prompt_sha256`, `prompt_bytes` and
`prompt_file_blob_sha` pin those exact bytes.

## Known uncovered items

- No storage-adapter change: the dual-write and the indeterminate mark live in
  the in-memory `ForgetFenceSnapshotStore`. Nothing in this branch exercises a
  real database, a restart, or a torn write.
- `clear_legacy_snapshots` is provided but never called; the backfill that would
  use it is out of scope, so legacy stock cannot go to zero inside this branch
  and `legacy_read_retirement_gate` cannot yet pass.
- No migration of existing persisted rows and no downgrade path: a legacy row is
  never attributed, so an existing deployment keeps carrying `Unknown` rows
  until an out-of-band backfill runs.
