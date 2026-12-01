---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "The implementation scope, prompt snapshot identity and local test measurements are recorded from the same authoring session. Prompt provenance is NOT_VERIFIED; independent review and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-611 Session Evidence

## Session role / use case

IMPLEMENTER — turn section 2 of
`09-security-governance/principal-actor-and-authorization-contract.md` into an
executable Rust contract inside `crates/memory-authorization`, with in-module
unit tests that fail closed on every rejected case.

The work is carried by PR #2019 in `oahcom/AiMemoryBrainArchitecture`, branch
`feat/2026-12-01-authz-scope-binding`, targeting `main`. The recorded base
commit is `d448fd6f657c70e6748870745848e81989e65983`; the recorded head is
`9f77c3b75dfb69654f847d9962b0d7d7dad06383`.

## AI involvement

The authoring session (9Router Hermes, `9router_hermes`) produced
`crates/memory-authorization/src/scope_binding.rs`, the `mod`/`pub use` wiring
in `crates/memory-authorization/src/lib.rs`, and the six `scope_binding_*`
unit tests. The executor ran the local verification commands and prepared the
Issue, the claim ref and this PR. No independent writer contributed.

## What was built

| Requirement | Test |
| --- | --- |
| eight typed dimensions, no free-text slot | `scope_binding_accepts_all_eight_typed_dimensions` |
| declared-but-absent dimension is a denial | `scope_binding_rejects_missing_declared_dimension` |
| environment-dependent op without environment; free-text label is not a binding | `scope_binding_rejects_environment_dependent_operation_without_environment` |
| wildcard / blank / padded / over-long rejection | `scope_binding_rejects_wildcard_blank_padded_and_overlong_values` |
| fingerprint deterministic, order independent, dimension-discriminating | `scope_binding_fingerprint_is_deterministic_and_order_independent` |
| same dimension, different value is a conflict | `scope_binding_rejects_conflicting_dimension` |

`ScopeBindingFingerprint` is FNV-1a 64 over `b"scope-binding-v1"` followed by
`[dimension u8][length u32 LE][value bytes]` ordered by dimension ordinal. It
is documented in the module as a decision-cache key only, never a security
digest, and deliberately not `DefaultHasher`. The all-eight-dimension sample is
pinned to `93ac7d96833f2429`, computed independently of the implementation.

## Verification reproduced in this session

```powershell
cargo test -p memory-authorization
cargo clippy -p memory-authorization --all-targets -- -D warnings
cargo fmt --check -p memory-authorization
```

```text
test result: ok. 28 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
clippy: exit 0
fmt --check: exit 0
```

## Limits of this evidence

- Actions check conclusions on the exact head are not asserted here.
- No independent review is recorded for AID-2026-611.
- No Owner acceptance is asserted.
- Prompt provenance is NOT_VERIFIED.
