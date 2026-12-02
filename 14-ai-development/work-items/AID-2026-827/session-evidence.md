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

Registration record for the delegation epoch-cascade unit of the five-way split
ruled by the Owner (`reply-6b0ce1c9-112443.md`, Q1 = B). This unit covers §13
delegation and is the sole merge vehicle for the delegation contract: the earlier
`work/authz-delegation` branch at `4adcd723bc` is superseded and is not pushed
again. The platform recorded no AI session identity, so the session identity is
`NOT_RECORDED`.

## Actual AI input

The prompt that produced the branch head is `NOT_AVAILABLE`: the implementation
session's original assignment text was not retained, so no digest of it can be
published. The registration assignment is: take
`feat/2026-12-01-authz-delegation-epoch-cascade-v2`, merge `origin/main` into it
without rebase or force push, verify the crate, register `AID-2026-827` with this
manifest and evidence file, render its INDEX row, open one pull request against
`main`, and claim it with a create-only claim record bound to that pull request.
Do not merge the pull request.

## AI-visible output

Three source files carry the change (+664 / -45 at `c9d17a7b43`):
`crates/memory-authorization/src/delegation.rs` (+166),
`crates/memory-authorization/src/delegation_validity.rs` (+535) and
`crates/memory-authorization/src/lib.rs` (export list extended, +8 / -5 lines).
`origin/main` at `5a7e9f969e` was then merged in as `a88d6e4e9a`; the three files
auto-merged with no textual conflict and no manual resolution was needed.

The branch makes §13's epoch cascade a property of the chain instead of a
per-grant lookup:

- `DelegationGrantV2` is a v1 grant plus `PolicyDomain` and the chain epoch. Both
  new fields are private and set together in one constructor, so a v2 grant
  cannot be built without them; that is what makes the epoch comparison total
  rather than optional.
- `DelegationChainV2` groups v2 grants, and `EffectiveDelegationV2` is the
  authority a chain yields, bound to the epoch it was proven under.
- The v1-to-v2 chain conversion always fails on purpose. A v1 chain carries no
  epoch dimension, so there is no faithful v2 form of it; inventing a domain or
  an epoch would silently upgrade a chain into a contract it was never issued
  under.
- `DelegationEpochCheck` holds the current epoch of exactly one policy domain and
  has no public constructor from a bare epoch: the value must come from
  `PermissionEpochRegistry::watermark`, so a caller cannot present a stale
  watermark as current.
- `validate_delegation_validity_v2` runs a documented fail-closed order: a
  missing or out-of-ceiling depth configuration stops the evaluation; every grant
  must share one policy domain and one epoch, that domain must be the one the
  watermark was read for, and the epoch must equal it — one comparison, not a
  lookup per grant; then the shared chain core runs with the injected depth
  limit; then expiry and target binding, as in v1.
- The failure taxonomy is explicit: a v1 chain offered where the v2 contract is
  required, grants disagreeing on domain or epoch, an epoch belonging to another
  policy domain, `chain_epoch < current` (the whole chain is superseded), and
  `chain_epoch > current` or an unprovable watermark.
- `DelegationDepthConfig` is the authority-injected depth limit. There is
  deliberately no `with_max_depth`-style builder on the chain: the limit arrives
  as configuration, `new` rejects zero and anything above
  `MAX_DELEGATION_HARD_DEPTH`, and `checked_limit` re-checks the stored value at
  use so a future constructor that skips `new` cannot widen the ceiling. A
  missing configuration is its own error rather than a defaulted depth (Owner
  ruling O-7).
- `validate_delegation_validity` keeps its v1 signature and semantics (Owner
  ruling O-6); the v2 entry point is additive beside it.

## Verification performed at the merged head

All three commands were executed in a fresh worktree at `a88d6e4e9a`:

- `cargo test -p memory-authorization`: 154 unit tests, 5 integration tests
  (`tests/epoch_monotonic_authorization.rs`) and 2 doc tests pass, 0 failed,
  0 ignored. The tree declares 159 `#[test]` functions, of which 24 are
  delegation tests (`delegation.rs` 8, `delegation_validity.rs` 16).
- `cargo clippy -p memory-authorization --all-targets -- -D warnings`: exit 0,
  no diagnostics.
- `cargo fmt -p memory-authorization -- --check`: exit 0, no diff.
- `git grep -n "EpochDomain\|EpochAssessment\|EpochRegistryError" --
  crates/memory-authorization`: no match (exit 1), so no residue of the abandoned
  registry-error naming remains in the crate.
- Every delegation export that exists on `main` is still exported from the crate
  root: `validate_delegation_chain`, `DelegationChain`, `DelegationGrant`,
  `DelegationGrantRef`, `EffectiveDelegation`, `MAX_DELEGATION_DEPTH`,
  `validate_delegation_validity`.
- The v2 path contains no per-grant revocation callback: `revoked: impl Fn`
  does not occur anywhere in the crate. The only `revoked:` parameter is the v1
  `revoked: &[DelegationGrantRef]` slice in `validate_delegation_validity`, which
  is the pre-existing v1 surface kept for signature parity, and the v2 entry
  point never consults it — it compares one chain epoch against one domain
  watermark instead.

## Known uncovered items

- One domain per chain. A chain that crosses domains is rejected, not modelled,
  so a legitimate cross-tenant delegation cannot be expressed under the v2
  contract.
- No persistence: `DelegationGrantV2` and `DelegationChainV2` are values. Nothing
  in this branch stores, reloads or re-verifies a chain.
- The epoch is read once per validation. A chain validated across a registry
  advance is not re-checked inside the call; the caller is responsible for the
  currency window.
- The v1 chain conversion is a permanent dead end by design; no migration path
  from an existing v1 chain to a v2 one exists, so v1 chains stay v1 forever.
- The v1 `revoked: &[DelegationGrantRef]` surface is retained for signature
  parity and is not carried into v2; a caller that relied on per-grant revocation
  has no v2 equivalent and must express revocation by advancing the domain epoch.
