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
        - "14-ai-development/work-items/AID-2026-401/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "This record transcribes supplied implementation measurements and test results. It does not claim an independent rerun, GitHub CI execution, review or acceptance."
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
    canonical_scope: "Implementation measurements and verification evidence for AID-2026-401 Stage 1 memory authorization."
    canonical_scope_id: "ai-development/aid-2026-401-evidence"
    canonical_scope_keywords:
      - "AID-2026-401"
      - "memory-authorization"
      - "Stage 1"
      - "authorization"
      - "verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-401

## 1. Evidence boundary

This document records the implementation measurements and verification results supplied for AID-2026-401.

Repository:

`oahcom/AiMemoryBrainArchitecture`

Work item:

`AID-2026-401`

Task-start base:

`96e01d9d04717b2b110ac33317b05e5b60480aa0`

Working tree:

`D:\code\wt-authz1`

Branch:

`feat/aid-authz-stage1`

The implementation is reported as present in the working tree but has not been committed or pushed.

The evidence in this document is a transcription of supplied operator measurements. It is not a claim that the authoring session independently reran the commands.

## 2. Implementation artifacts

| Artifact | Size | SHA-256 |
|---|---:|---|
| `crates/memory-authorization/Cargo.toml` | 188 bytes | Not supplied |
| `crates/memory-authorization/src/lib.rs` | 45,879 bytes | `2990D7B0B40A4D2B2587708FC696817B9B480ACA4F6D5EA2E13C86239FFF8400` |
| `_scratch/lcs/authz-impl-files/crates/memory-authorization/src/lib.rs` | 45,891 bytes | `CF4D3DB45FFCF98E3776B4A38FF0A15E7BC7F4459B6C84E759AFEBF76C2B6124` |
| `_scratch/lcs/authz-impl-r1.md` | 47,982 bytes | `5F38A9A0E38CA98CC8FBC7AF031EB8C16717A8747043DA0AA61F4D74BB45593B` |
| `_scratch/lcs/authz-mutation.md` | 5,602 bytes | `53D235E26332408949BCD2FB3BDE38B7C9E393A9187841493A6661C9043C4F69` |

The delivery mirror is:

`_scratch/lcs/authz-impl-files/crates/memory-authorization/src/lib.rs`

The supplied comparison establishes:

- The delivery mirror is 45,891 bytes.
- Its SHA-256 is `CF4D3DB45FFCF98E3776B4A38FF0A15E7BC7F4459B6C84E759AFEBF76C2B6124`.
- Removing the initial BOM and opening Rust fence produces the working-tree source bytes.
- The measured comparison result is `identical: True`.

The authoritative working-tree implementation source is:

`crates/memory-authorization/src/lib.rs`

Its measured size is 45,879 bytes.

Its SHA-256 is:

`2990D7B0B40A4D2B2587708FC696817B9B480ACA4F6D5EA2E13C86239FFF8400`

The implementation delivery source document is:

`_scratch/lcs/authz-impl-r1.md`

Its SHA-256 is:

`5F38A9A0E38CA98CC8FBC7AF031EB8C16717A8747043DA0AA61F4D74BB45593B`

## 3. Workspace integration

The supplied working-tree changes include:

| Path | Change |
|---|---|
| `Cargo.toml` | Register `crates/memory-authorization` after `crates/memory-domain` |
| `Cargo.lock` | Add seven lines for the new package |
| `crates/memory-authorization/Cargo.toml` | New 188-byte crate manifest |
| `crates/memory-authorization/src/lib.rs` | New 45,879-byte implementation |

The crate manifest declares:

`memory-domain`

as its dependency.

The lockfile registers:

- Package: `memory-authorization`
- Version: `0.1.0`
- Dependency: `memory-domain`

No production runtime integration is established by these workspace changes.

## 4. Unit-test evidence

The supplied command was:

```bash
cargo test -p memory-authorization
```

The reported result was:

```text
22 passed
0 failed
doc-tests: 0
```

The 22 test names are:

1. `authz_rejects_scope_not_in_grant`
2. `authz_rejects_cross_scope_resource`
3. `authz_rejects_epoch_below_high_watermark`
4. `authz_rejects_revoked_decision`
5. `authz_rejects_decision_replay_on_other_resource`
6. `authz_rejects_duplicate_publication`
7. `authz_rejects_missing_capability`
8. `authz_rejects_absent_decision_ref`
9. `authz_rejects_indeterminate_authority`
10. `authz_rejects_unavailable_authority`
11. `unavailable_production_authority_rejects_authorization`
12. `unavailable_production_authority_rejects_revalidation`
13. `timestamp_rejects_invalid_calendar_date`
14. `timestamp_accepts_valid_utc_value`
15. `scope_set_requires_every_requested_scope`
16. `pending_decision_is_not_proof`
17. `authority_revalidation_error_is_preserved_without_consuming_decision`
18. `denied_effect_is_not_allow`
19. `unauthenticated_principal_is_rejected`
20. `replay_guards_are_instance_isolated`
21. `authz_rejects_empty_required_scope_set`
22. `empty_granted_scope_set_is_not_authorization`

The result is an operator-supplied local measurement.

It is not a GitHub Actions result and is not represented as an independent execution by this authoring session.

## 5. Mutation negative-control evidence

The mutation report is:

`_scratch/lcs/authz-mutation.md`

Measured size:

`5,602 bytes`

SHA-256:

`53D235E26332408949BCD2FB3BDE38B7C9E393A9187841493A6661C9043C4F69`

Three negative controls were supplied.

### 5.1 Scope-subset predicate

The scope-subset enforcement line was removed.

The test:

`authz_rejects_scope_not_in_grant`

became red.

Observed mismatch:

```text
Ok(())
vs
Err(ScopeNotGranted)
```

This demonstrates that the test detects removal of the requested-scope-subset predicate.

### 5.2 Pending-decision rejection

The pending-decision `MissingDecision` rejection was removed.

The test:

`pending_decision_is_not_proof`

became red.

This demonstrates that the test detects removal of the pending-decision rejection.

### 5.3 Epoch high-watermark predicate

The epoch high-watermark comparison was removed.

The test:

`authz_rejects_epoch_below_high_watermark`

became red.

Observed mismatch:

```text
Err(EpochStale)
```

This demonstrates that the test detects removal of the epoch-staleness rejection.

### 5.4 Mutation evidence boundary

The three experiments were conducted using the sequence:

1. Remove one targeted implementation line.
2. Run the tests.
3. Observe the corresponding test failure.
4. Restore the implementation.

These are three demonstrated negative controls.

They are not exhaustive mutation testing and do not establish that every authorization predicate has been mutation-tested.

## 6. Authorization properties covered

The supplied implementation and test inventory cover these Stage 1 security properties:

| Property | Expected behavior |
|---|---|
| Scope subset | Reject requested scope outside grant |
| Resource isolation | Reject cross-scope resource access |
| Epoch freshness | Reject epoch below high-watermark |
| Revocation | Reject revoked authority decision |
| Decision replay | Reject reuse against another resource |
| Publication uniqueness | Reject duplicate publication |
| Capability | Reject missing capability |
| Decision reference | Reject absent decision reference |
| Authority certainty | Reject indeterminate authority |
| Authority availability | Reject unavailable authority |
| Production authorization | Fail closed when production authority is unavailable |
| Production revalidation | Fail closed when production authority is unavailable |
| Timestamp | Reject invalid calendar dates |
| UTC parsing | Accept valid UTC values |
| Scope-set completeness | Require every requested scope |
| Pending decision | Pending is not proof of authorization |
| Revalidation error | Preserve error without consuming decision |
| Denied effect | Denied is not allow |
| Principal authentication | Reject unauthenticated principal |
| Replay isolation | Isolate independent authorization instances |
| Empty required scopes | Reject empty required scope set |
| Empty granted scopes | Reject empty granted scope set |

The table describes the supplied Stage 1 test contract. It does not assert production deployment or universal runtime enforcement.

## 7. Work-item identity and lifecycle

| Field | Value |
|---|---|
| Work Item | AID-2026-401 |
| Title | Implement Stage 1 memory authorization core |
| Class | AUTHZ/SECURITY |
| Risk | R2 |
| Status | IMPLEMENTED |
| ID status | PROVISIONAL |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Base branch | main |
| Task-start base | `96e01d9d04717b2b110ac33317b05e5b60480aa0` |
| Branch | `feat/aid-authz-stage1` |
| Working tree | `D:\code\wt-authz1` |
| Tracking Issue | PENDING |
| Acceptance authority | NOT_ASSIGNED |
| Commit | Not yet created |
| Push | Not performed |
| Pull request | PENDING |
| CI | NOT_RUN |
| Independent reviewer | NOT_ASSIGNED |

The identifier AID-2026-401 is the supplied pre-allocation.

The supplied numbering facts are:

- AID-2026-380 is merged.
- AID-2026-381 through AID-2026-400 were skipped to avoid collision.

No GitHub Issue number or PR number is asserted.

## 8. Prompt and session evidence

The authoritative task specification is:

`14-ai-development/work-items/AID-2026-401/prompt-v1.md`

The execution-source instruction is:

`14-ai-development/work-items/AID-2026-401/prompt-v1-executed.md`

Its required content is the single operator instruction:

```text
OPERATOR: copy _scratch/lcs/authz-impl-r1.md bytes verbatim
```

The session record is:

`14-ai-development/work-items/AID-2026-401/session-evidence.md`

The implementing AI session is:

`NOT_RECORDED`

The session reference status is:

`NOT_RECORDED`

The actual session identifier and original prompt transmission have not been established by the supplied evidence.

No session ID, prompt transmission digest or byte count is invented.

## 9. Remaining verification and acceptance boundaries

The following repository checks are required on the completed branch:

```bash
python scripts/check_document_management.py --require-changed
python scripts/check_document_management.py --strict
python scripts/check_traceability.py
python scripts/check_line_endings.py
python scripts/check_repository_hygiene.py
git diff --check
```

The following implementation command has the supplied successful local measurement:

```bash
cargo test -p memory-authorization
```

The completed branch must additionally verify:

- The new crate is included in workspace resolution.
- The lockfile contains the expected package and dependency.
- The implementation source matches the pinned SHA-256.
- The five work-item records exist.
- The prompt SHA-256 matches the final prompt bytes.
- The prompt Git blob SHA matches the final prompt blob.
- The initial-registration trace declaration is valid.
- The INDEX row is unique and uses the correct manifest link.
- The prompt execution snapshot is copied from the specified delivery source without byte modification.

No GitHub Actions result is available in the supplied evidence.

No independent review is recorded.

No Owner acceptance is recorded.

No production deployment or end-to-end runtime authorization claim is made.

## 10. Final evidence disposition

The supplied measurements support the following disposition:

- Stage 1 crate implementation: IMPLEMENTED.
- Unit-test evidence: 22 passed, 0 failed.
- Mutation negative controls: 3 demonstrated.
- Workspace registration: supplied as present.
- Lockfile registration: supplied as present.
- Source integrity: working-tree source matches the delivery mirror after the specified prefix removal.
- Implementation commit: NOT_ASSIGNED.
- Merge commit: NOT_ASSIGNED.
- PR: PENDING.
- CI: NOT_RUN.
- Independent review: NOT_ASSIGNED.
- Acceptance authority: NOT_ASSIGNED.
- Implementing AI session: NOT_RECORDED.
- Production integration: OUT_OF_SCOPE.

This evidence record distinguishes measured implementation results from pending repository integration, review and acceptance decisions.
