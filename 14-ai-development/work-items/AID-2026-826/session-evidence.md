---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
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

Registration record for the O-5 payload-binding unit of the five-way split ruled
by the Owner (`reply-6b0ce1c9-112443.md`, Q1 = B). The platform recorded no AI
session identity, so the session identity is `NOT_RECORDED`, and the original
executed prompt was not retained by the drafting session, so the prompt
provenance is `NOT_AVAILABLE`.

## Actual AI input

来源：实际下发给子代理的任务书。`prompt-v1.md` in this directory is the verbatim
assignment text delivered to the executing subagent, including the
"Windows PowerShell，禁止 WSL" constraint, the context, the numbered steps, the
boundary and the report requirements, followed by the two later instructions
(freshness self-check and the Owner ruling) verbatim and unsummarised. Its
SHA-256 is pinned in `manifest.yaml` (`prompt_sha256`) against the blob
`prompt_file_blob_sha`.

ChatGPT 会话侧原始裁决请求 NOT_AVAILABLE: the orchestration session's own
request text to the reviewing ChatGPT conversation is not held by this work
item, so no digest is claimed for it and none is implied by the prompt pin
above.

The registration assignment is: take `feat/2026-12-01-authz-payload-binding-o5` at `c3fc7ecb33`,
merge `origin/main` into it (never rebase, never force push), resolve conflicts
in `payload_binding.rs` only, verify, write the manifest and this evidence file,
render its INDEX row, then claim it with a create-only claim record bound to the
registration pull request. Do not merge the pull request.

## AI-visible output

One file differs from `origin/main` (one merge commit plus the work-item
registration): `crates/memory-authorization/src/payload_binding.rs`
(+779 / -63 against `origin/main`). The crate root is not touched
(`git diff origin/main -- crates/memory-authorization/src/lib.rs` is empty), so no
export changes.

The branch takes Owner ruling O-5 into the binding model: a payload claim is not
bound until the policy domain and the issuing authority are compared too.

- `ClaimField` grows from six to eight dimensions: `ActorRef`, `ProducerId`,
  `AdapterId`, `Tenant`, `Project`, `Environment` plus the new `PolicyDomain`
  and `Issuer`. `DIMENSIONS` becomes 8 and `ClaimField::ALL` enumerates all of
  them, so the "compare everything" path now includes the two new fields.
- `Issuer` reuses the v1 `issuer_id` dimension rather than duplicating it;
  `PolicyDomain` carries the three-dimensional domain (tenant, grant domain,
  issuer). Epoch and sequence are deliberately not repeated as claim fields -
  they are keyed by the same domain and checked by `bind_policy_domain`.
- `AuthenticatedContext` carries the O-5 policy domain when the transport
  attested one, and has no public constructor: only a transport that verified a
  signature and a session can assert it, and no comparison result produces one.
  It is the single definition in the crate.
- `VerifiedTransport::attest` refuses a missing policy domain or issuer, and
  refuses a policy domain that contradicts the authenticated tenant or issuer.
  The failure is a refusal, never a default.
- `VerifiedTransport::bind` is the strict shape: an absent, blank or wildcard
  claim, an unknown claim field, or a blank correlation id all fail closed. A
  match proves agreement only and yields `()`.
- `verify_payload_binding` keeps the direct-comparison shape: only dimensions the
  payload asserts are compared, and a claim that names a dimension the context
  does not carry is still rejected rather than skipped. Unknown claim fields are
  rejected in both shapes - nothing is ignored because it was not recognised.
- `bind_policy_domain` proves the transport belongs to an epoch partition before
  any epoch or sequence is trusted, comparing tenant, grant domain and issuer
  against the authenticated ones.
- Every rejection is paired with a `SecurityAuditEvent` carrying the decision,
  the field name and a correlation id - never a claim value and never an
  authenticated value.

## Merge with main

`origin/main` was merged into the branch (never rebased, never force-pushed).
The merge was conflict-free: `binding.rs` had already been removed on this
branch and `payload_binding.rs` had been added on main, so git combined the
rename/delete with the extension without a textual conflict, and the merged file
was reviewed for duplicate definitions before verification. No file was taken
wholesale from `origin/main`.

## Verification

Executed against the merged worktree:

- `cargo test -p memory-authorization`: 163 tests pass (158 unit tests in
  `src/lib.rs`, 5 integration tests in `tests/epoch_monotonic_authorization.rs`)
  and 2 doc tests pass; 0 failed, 0 ignored. The static inventory independently
  counts 163 `#[test]`/`#[tokio::test]` functions under
  `crates/memory-authorization` (`src` + `tests`), 22 of them inline in
  `payload_binding.rs`, so the inventory and the run agree.
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: exit 0,
  no diagnostics.
- `cargo fmt -p memory-authorization -- --check`: exit 0, no diff.

Structural checks:

- `git grep -n "EpochDomain" -- crates/memory-authorization`: no match.
- `git ls-files crates/memory-authorization/src/*binding*.rs`: exactly
  `payload_binding.rs` and `scope_binding.rs`.
- `AuthenticatedContext` has one definition, in `payload_binding.rs`.
- `git diff origin/main -- crates/memory-authorization/src/lib.rs`: empty.

## Known uncovered items

- The widening is source-compatible but not behaviour-compatible: any existing
  caller whose payloads do not carry `policy_domain` and `issuer` now fails
  closed. No caller outside this crate is migrated here, and no deprecation or
  staged-rollout path is provided.
- The issuer is compared as a string. No trust-anchor resolution, key lookup or
  revocation of the issuer happens in this file.
- No end-to-end transport is exercised: `VerifiedTransport` is a seam, and the
  branch supplies no adapter that actually verifies a signature and a session.
- The audit event is a value, not a sink - nothing in this branch emits it.
