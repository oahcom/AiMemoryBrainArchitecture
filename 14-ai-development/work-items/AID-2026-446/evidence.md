---
document_metadata:
  domain: ai-development
  role: work-item-evidence
  steward: R29 Authority Maintainer (delegated)
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: Evidence record prepared under delegated authority against the pinned base snapshot
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-446 — Evidence

## 1. Authority

Authorization source: `操作方 2026-11-30 指令，经协调方代行，非自然人签署`.

这是代行授权，不是自然人签署。

Implementing AI session: `6b0d0df0-1874-83ec-99e7-042b1fc62568`.

Base commit:

`58668e08f967b5a3190786e3840f5c9d3c1c5159`

## 2. Scope

Issue: `#262`.

This work item records:

- R29 C3/C4 carrier-description corrections;
- B-group C11 `EXCLUDE` disposition;
- the anchor ownership partition;
- priority and exhaustiveness status;
- AC6 retained as `[ ]`.

## 3. Evidence findings

### C3

The quote `InvalidReference,` exactly matches `crates/memory-storage/src/lib.rs:11`.

The substantive semantic concern is reuse of `InvalidReference` at `crates/memory-storage-sqlite/src/lib.rs:298` and `:317` for unrelated conditions.

### C4

The quote `if !proof.publication_participant_admitted || !proof.protected_visibility_authorized {` exactly matches `crates/memory-compiler/src/lib.rs:653`.

The branch at lines 653-658 returns `PublicationDisposition::Suppressed`, not `Blocked`.

### B-group C11

Review comment `7153382475` does not provide a C11 assertion body. The delegated B-group disposition is `EXCLUDE`. The audit row remains C-28.

### Anchor partition

`28 = 14(A) + 10(B) + 2(additional support C-08/C-27) + 2(excluded C-26/C-28)`

- A: C-01..C-07, C-09..C-11, C-13..C-16.
- B: C-12, C-17..C-25.
- Additional support: C-08, C-27.
- Excluded: C-26 (B-group C5), C-28 (B-group C11).

## 4. AC6 determination

- Condition 1: `[x]`.
- Condition 2: `[x]`.
- Condition 3: `[ ]`.
- Condition 4: `[ ]`.
- Final: `[ ]`.

The review comment supplies the aggregate `22 = A11 + B11`, but not the individual A01-A11 and B01-B11 proposition bodies. Consequently, a 22/22 forward mapping cannot be established without inventing propositions.

The mechanism result `anchors=26 verified=24 mismatch=1 partial=1 not_reproducible=0` is retained as a mechanism measurement. It is not treated as proof that all 22 declarations have been individually mapped.

## 5. Hash and registration limitations

No prompt SHA-256, prompt blob SHA, implementation commit SHA, or merge commit SHA is asserted by this record.

The manifest uses `NOT_RECORDED` for unavailable hash and commit fields. The executing operator must populate any template-required values from actual repository and Git evidence. No value may be fabricated.

## 6. Not performed / not claimed

- CI execution or successful CI result: not claimed.
- Independent review: not performed or claimed.
- Owner acceptance: not performed or claimed.
- Issue #262 body modification: not performed.
- PR creation or merge: not claimed.
- Natural-person signature: not claimed.
