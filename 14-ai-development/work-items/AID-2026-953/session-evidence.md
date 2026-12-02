---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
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

# AID-2026-953 — Session Evidence

## Work item identification

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base: `origin/main` = `97f68978b7`
- Branch: `feat/v3c-br02-evidence-contract`
- Work Item ID: `AID-2026-953`
- Claim reference: `refs/heads/aid-claims/AID-2026-953`
- Contract: `ARCH_FREEZE_2180_2186_V3.md` §3 (`BR-02`), issue `#2181`

## Session output

### 1. `memory-authorization::AuthorizationEvidence`

`crates/memory-authorization/src/evidence.rs` (new, 164 lines).

- Fields are private: `principal`, `tenant`, `scopes`, `operation`, `permission_epoch`,
  `expires_at`, `decision_ids`.
- The single constructor is `from_verified_authorization(VerifiedAuthorization, &PolicyDomain)`.
  It consumes a value only the authority trait's default issuance path can produce, then
  refuses a non-`Allow` effect, an unauthenticated principal, an empty granted scope set,
  and an Absent/Pending decision reference. There is no raw `u64` input anywhere.
- No `Deserialize`, no `Serialize`, no `new_unchecked`, no `From<u64>` — and no serde
  dependency in the crate, so the deserialization path cannot be compiled, let alone called.

### 2. `memory-store::ForgetFenceEvidence` and `CommitEvidence`

`crates/memory-store/src/evidence.rs` (new, 442 lines).

- `ForgetFenceEvidence::from_admitted_read` consumes an attributed
  `ForgetFenceSnapshotV3` (a legacy two-part snapshot carries no tenant and is rejected
  upstream as `Unknown`) plus a `FenceAdmissionReceipt` issued by `ForgetFence::admit`.
  A receipt for a non-read operation and a blocking fence state are both refused
  (`FenceOperationIsNotARead`, `BlockingFenceState`), never defaulted.
- `CommitEvidence::from_commit_receipt` consumes a real `CommitReceipt`; its
  `commit_sequence` is the only source of the canonical-commit dimension.

### 3. Seven-dimension membrane

`verify_cross_evidence(&AuthorizationEvidence, &ForgetFenceEvidence, &CommitEvidence, &Timestamp)`.

| Dimension | Comparison | Error variant |
| --- | --- | --- |
| Principal | authorization ↔ fence ↔ commit | `PrincipalMismatch` |
| Tenant | authorization ↔ fence ↔ commit | `TenantMismatch` |
| Scope | granted scope set ↔ fence scope set, both directions | `ScopeMismatch` |
| Operation | authorization operation ↔ receipt-derived read operation | `OperationMismatch` |
| PermissionEpoch | authorization ↔ fence ↔ commit | `PermissionEpochMismatch` |
| ForgetFence | fence resource/state ↔ commit-observed fence, plus blocking check | `ForgetFenceMismatch` |
| CanonicalCommit | fence observed commit ↔ commit sequence | `CanonicalCommitMismatch` |
| Freshness | `expires_at <= now` | `AuthorizationExpired` |

Each dimension is its own `if` statement with its own `return`, not one fused `&&`.

### 4. Placement deviation, stated rather than hidden

The frozen spec places this membrane on `VerifiedReadAuthority::verify` in `memory-runtime`.
`memory-runtime` declares only `memory-authorization`, and
`scripts/ci/crate_layers.json` has no `memory-runtime -> memory-store` declared normal edge,
so adding that dependency would require editing the layering baseline — out of scope for this
lane and owned by the `#2180` dependency-matrix work. The membrane therefore lives in
`memory-store`, the only crate that already sees all three evidence types. Migration is a
move of one function plus one declared edge; no logic changes.

## Negative proof: the serde escape hatch

Two runnable assertions in `memory-authorization`, plus one compile-time assertion:

1. `evidence_module_has_no_serialization_or_unchecked_path` reads its own module source with
   `include_str!`, strips comments, cuts at `#[cfg(test)]`, and asserts that none of
   `Deserialize`, `Serialize`, `serde`, `new_unchecked`, `From<u64>`, `from(u64)` appears in
   the production token stream.
2. `crate_manifest_has_no_serde_dependency` asserts `crates/memory-authorization/Cargo.toml`
   contains no `serde`, so a future derive could not compile silently.
3. A `compile_fail` doctest asserts E0451 for the private-field struct literal.

`serde_json::from_str::<AuthorizationEvidence>` is not expressible: `memory-authorization`
has no `serde`/`serde_json` dependency at all, so the trait bound cannot be satisfied and the
call cannot be compiled. This is stated as a structural fact rather than demonstrated with
`trybuild`, which would require adding a dependency this lane may not add.

## Deferred, registered in the PR body

- Deleting `AuthorityProvider: Sealed`.
- `DerivedIndexWatermark` and the single `derive(IndexWatermark, ..)` conversion: it needs
  `memory-storage::IndexWatermark`, which does not exist yet (`IndexWatermark` is still a
  `memory-runtime` type), and a `memory-runtime -> memory-storage` edge. Writing it now would
  mean fabricating `verified_generation` or defaulting `has_gap`, which the contract forbids.

## Verification (exact head, local)

| Command | Exit |
| --- | --- |
| `cargo test -p memory-authorization -p memory-store -p memory-runtime --no-fail-fast` | 0 |
| `cargo test --workspace --no-fail-fast` | 0 (1651 passed, 122 test targets, 0 failed) |
| `cargo clippy -p memory-authorization -p memory-store -p memory-runtime --all-targets -- -D warnings` | 0 |
| `cargo fmt --all --check` | 0 |

Diff shape: 613 added lines, 0 deleted lines, 4 files (2 new modules, 2 re-export blocks).
No `Cargo.toml`, no `memory-domain`, no existing function body touched.
