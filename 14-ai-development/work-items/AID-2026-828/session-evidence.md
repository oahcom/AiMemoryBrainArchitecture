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

Registration record for one of five authorization work items whose Owner ruling
(`reply-6b0ce1c9-112443.md`, Q1 = B) splits the #2096 follow-up work into five
independently claimed units, all registered in a single commit on
`feat/2026-12-01-authz-baseline-rebuild`. This item covers the revocation handle.
The platform recorded no AI session identity for this work, so the session
identity is `NOT_RECORDED`; no free-text session label is asserted.

## Actual AI input

Two different things are recorded here, and they must not be conflated.

**What is held.** `prompt-v1.md` in this directory is the assignment that was
actually dispatched to the implementing subagent for this branch. Its body —
everything below the closing `---` of the front matter — is that assignment
verbatim: same wording, same order, nothing added, removed, summarised or
polished. The `document_metadata` header above it is not part of the dispatched
text: GOV-DOC-002 (DM-01) requires every governed document to carry one, and it
was prepended when this work item was relanded, which is why the pinned size is
480 bytes larger than the dispatched payload. The manifest therefore pins the
file as committed, front matter included
(`prompt_sha256`, `prompt_bytes`, `prompt_file_blob_sha`), with the pinned bytes
equal to the file at this commit. Its provenance is therefore "the task book
actually issued to the subagent, plus a gate-required metadata header", not a
reconstruction of one.

**What is not held.** The ChatGPT-side request that produced the Owner ruling on
this work item — the text sent to the ruling session, together with that
session's own transcript — is `NOT_AVAILABLE`. It was not retained by this
session, and no part of it is reproduced, paraphrased or reconstructed here.
`prompt-v1.md` is **not** that conversational prompt and must not be read as
one: `executed_prompt_provenance` stays `NOT_VERIFIED` for the ruling-session
request, and the platform recorded no AI session identity for this work, so
`implementing_ai_session` stays `NOT_RECORDED`.

What this record establishes is only that the dispatched assignment is
reproduced exactly. It does not establish what was asked of the ruling session,
and it does not claim that any missing conversational text has been recovered.

## AI-visible output

The branch changes three files against `main` (+844 / -3, three commits: the v2
port, the merge of main, and one header-comment fix in the export test):

- `crates/memory-authorization/src/revocation.rs` (+722): the v2 identity and
  evaluation path. `RevocationHandleV2` carries `RevocationKind`, target
  `OpaqueId`, the three-dimensional `PolicyDomain`, `PermissionEpoch` and
  `RevocationEventSeq`. The issuer is read off the policy domain
  (`RevocationHandleV2::issuer` delegates to it) rather than taken as a second
  constructor argument, so an issuer that disagrees with the partition cannot be
  expressed. `RevocationBinding::bind` converts an untrusted event projection
  into a handle and returns an error when any canon §11 dimension is absent
  rather than substituting a default. `RevocationSnapshotV2` keys watermarks by
  exact domain+issuer: `record_watermark` refuses a watermark that moves
  backwards and leaves the prior mark in place, and `insert` refuses a handle
  that belongs to an untracked partition or lies beyond the contiguous applied
  sequence. `evaluate_revocation_v2` denies on unknown partition, epoch gap,
  sequence gap, offline snapshot, foreign issuer or domain (however large its
  epoch), sequence beyond the applied watermark, and a missing or `Unknown`
  state. `as_v1_handle` is an explicitly lossy projection for v1 callers and is
  never consulted by v2 evaluation.
- `crates/memory-authorization/src/lib.rs`: the revocation re-export list gains
  `evaluate_revocation_v2`, `RevocationBinding`, `RevocationEventSeq`,
  `RevocationHandleV2` and `RevocationSnapshotV2`; the v1 names stay.
- `crates/memory-authorization/tests/revocation_v2_export.rs` (+120, new): proves
  the exported v2 surface is constructible and usable from outside the crate,
  that a rebound handle compares equal, and that a handle from a foreign domain
  compares unequal.

## Verification recorded here

Re-run in a clean worktree at this branch head, against `main` merged in at
`5a7e9f969e`:

- `cargo test -p memory-authorization` —**162 passed, 0 failed**: 154 unit tests
  (`src/lib.rs`), 6 integration tests (5 in `tests/epoch_monotonic_authorization.rs`,
  1 in `tests/revocation_v2_export.rs`), 2 doc tests.
- `cargo clippy -p memory-authorization --all-targets -- -D warnings` —exit 0,
  no diagnostics.
- `cargo fmt -p memory-authorization -- --check` —exit 0, no diff.
- `git grep -n "EpochDomain" -- crates/memory-authorization` —no hits: the
  pre-rebuild epoch type name is fully retired from the crate.

The merge of `main` produced no conflicts and left the change surface at the
three files above, so nothing from `epoch_registry.rs`, `audit.rs`,
`decision_cache.rs`, `payload_binding.rs` or `delegation*.rs` enters this
branch's diff.

## Known uncovered items

- No wire or persistence migration for v1 handles: `as_v1_handle` drops issuer,
  domain, epoch and sequence by design, so a persisted v1 handle cannot be
  upgraded in place. Nothing in this branch performs that upgrade.
- No consumer migration: no crate outside `memory-authorization` is switched to
  `evaluate_revocation_v2` here.
- The snapshot store is in-memory; there is no storage adapter change and no
  restart or crash-recovery case for v2 watermarks.
