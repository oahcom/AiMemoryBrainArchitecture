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
      last_verification_note: "This is the authoritative task specification for AID-2026-401. Its SHA-256 is supplied through the manifest placeholder and must be calculated from the final file bytes."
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
    canonical_scope: "Authoritative task specification for Stage 1 memory authorization implementation."
    canonical_scope_id: "ai-development/aid-2026-401-prompt"
    canonical_scope_keywords:
      - "AID-2026-401"
      - "memory-authorization"
      - "authorization core"
      - "Stage 1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# AID-2026-401 — Stage 1 Memory Authorization Core

## 1. Objective

Implement and register the first stage of the memory authorization subsystem in:

`oahcom/AiMemoryBrainArchitecture`

The implementation target is the standalone Rust crate:

`crates/memory-authorization`

The crate is a security-sensitive authorization core. Its purpose is to make authorization decisions using the domain's memory resource, principal, scope, capability, authority decision and epoch concepts.

This work item is limited to Stage 1. It does not establish production deployment, complete runtime integration, or end-to-end authorization enforcement across all memory access paths.

## 2. Fixed repository and implementation inputs

The task-start base is:

`96e01d9d04717b2b110ac33317b05e5b60480aa0`

The implementation branch is:

`feat/aid-authz-stage1`

The implementation worktree is:

`D:\code\wt-authz1`

The supplied implementation files and measurements are:

| Artifact | Size | SHA-256 |
|---|---:|---|
| `crates/memory-authorization/Cargo.toml` | 188 bytes | Not supplied |
| `crates/memory-authorization/src/lib.rs` | 45,879 bytes | `2990D7B0B40A4D2B2587708FC696817B9B480ACA4F6D5EA2E13C86239FFF8400` |
| `_scratch/lcs/authz-impl-files/crates/memory-authorization/src/lib.rs` | 45,891 bytes | `CF4D3DB45FFCF98E3776B4A38FF0A15E7BC7F4459B6C84E759AFEBF76C2B6124` |
| `_scratch/lcs/authz-impl-r1.md` | 47,982 bytes | `5F38A9A0E38CA98CC8FBC7AF031EB8C16717A8747043DA0AA61F4D74BB45593B` |
| `_scratch/lcs/authz-mutation.md` | 5,602 bytes | `53D235E26332408949BCD2FB3BDE38B7C9E393A9187841493A6661C9043C4F69` |

The implementation source and delivery mirror have been compared byte-for-byte. Removing the initial BOM and opening Rust code fence from the delivery mirror produces bytes identical to the working-tree `src/lib.rs`.

The delivery implementation source is:

`_scratch/lcs/authz-impl-r1.md`

The implementation source of record is:

`crates/memory-authorization/src/lib.rs`

The original implementation must be preserved byte-for-byte. Do not reconstruct, reformat, normalize or independently rewrite it.

## 3. Required implementation boundary

The Stage 1 implementation consists of:

1. `crates/memory-authorization/Cargo.toml`
2. `crates/memory-authorization/src/lib.rs`
3. Root `Cargo.toml` workspace registration.
4. `Cargo.lock` dependency registration.

The crate depends on `memory-domain`.

The root workspace registration places:

`crates/memory-authorization`

immediately after:

`crates/memory-domain`

The lockfile contains:

- Package name: `memory-authorization`
- Version: `0.1.0`
- Dependency: `memory-domain`

Do not change existing memory-domain semantics to accommodate the authorization crate.

Do not expand this work into memory-runtime, persistence, database schema, retrieval, CI workflow, checker or branch-protection changes.

## 4. Authorization security requirements

The implementation must preserve the following authorization properties.

### 4.1 Scope enforcement

Every requested scope must be included in the granted scope set.

A requested scope not included in the grant must be rejected with the corresponding scope authorization error.

An empty granted scope set must not be interpreted as authorization.

An empty required scope set must be rejected rather than treated as an unrestricted request.

### 4.2 Resource isolation

A principal's authorization must not cross the resource scope boundary.

A decision issued for one resource must not be replayed against another resource.

### 4.3 Epoch freshness

Authorization must reject an epoch below the authority's high-watermark.

The epoch comparison is a security boundary, not an informational field.

### 4.4 Authority decision validity

The authorization core must reject:

- Revoked decisions.
- Pending decisions.
- Missing decisions.
- Absent decision references.
- Indeterminate authority.
- Unavailable authority.

A pending decision is not proof of authorization.

A denied effect is not an allow decision.

A missing decision must not be interpreted as implicit approval.

### 4.5 Principal and capability requirements

Unauthenticated principals must be rejected.

Required capabilities must be present.

Missing capabilities must not be treated as granted capabilities.

### 4.6 Replay and publication protection

The implementation must:

- Reject duplicate publication.
- Reject decision replay against another resource.
- Keep replay guards isolated between independent authorization instances.
- Preserve the authority revalidation error without consuming the decision.

### 4.7 Production unavailable authority

A production authority that is unavailable must fail closed.

Both initial authorization and revalidation must reject when the production authority is unavailable.

An unavailable authority must never silently become an allow decision.

### 4.8 Timestamp validation

Timestamp parsing must accept valid UTC values.

Invalid calendar dates must be rejected.

Validation must not accept a timestamp merely because its textual format resembles a UTC timestamp.

## 5. Required test inventory

The following 22 test names are the authoritative Stage 1 test inventory. Preserve their names exactly:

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

## 6. Verification evidence

The supplied local test result is:

```text
cargo test -p memory-authorization

22 passed
0 failed
doc-tests: 0
```

This result is an operator-supplied measurement. It must not be described as a fresh execution by another session.

Three mutation negative controls were performed.

### Mutation 1 — Scope-subset enforcement

Removing the scope-subset enforcement line causes:

```text
authz_rejects_scope_not_in_grant
```

to fail.

Observed mismatch:

```text
Ok(())
vs
Err(ScopeNotGranted)
```

### Mutation 2 — Pending decision rejection

Removing the pending-decision `MissingDecision` rejection causes:

```text
pending_decision_is_not_proof
```

to fail.

### Mutation 3 — Epoch high-watermark enforcement

Removing the epoch high-watermark comparison causes:

```text
authz_rejects_epoch_below_high_watermark
```

to fail.

Observed mismatch:

```text
Err(EpochStale)
```

These three experiments are negative controls. They demonstrate that the corresponding tests detect removal of the targeted authorization predicates.

The mutation report is:

`_scratch/lcs/authz-mutation.md`

Its SHA-256 is:

`53D235E26332408949BCD2FB3BDE38B7C9E393A9187841493A6661C9043C4F69`

Do not claim that these three mutation experiments constitute exhaustive mutation testing.

## 7. Workspace changes

The measured workspace changes are:

- Root `Cargo.toml`: add `crates/memory-authorization` after `crates/memory-domain`.
- `Cargo.lock`: add seven lines for the new package.
- New crate manifest: 188 bytes.
- New implementation source: 45,879 bytes.

The workspace changes must preserve existing package registrations and dependency resolution.

## 8. Governance and work-item registration

Register the work under:

`AID-2026-401`

The required files are:

- `14-ai-development/work-items/AID-2026-401/manifest.yaml`
- `14-ai-development/work-items/AID-2026-401/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-401/prompt-v1-executed.md`
- `14-ai-development/work-items/AID-2026-401/evidence.md`
- `14-ai-development/work-items/AID-2026-401/session-evidence.md`

Add one registration row to:

`14-ai-development/work-items/INDEX.md`

The manifest must use:

- `class: AUTHZ/SECURITY`
- `risk: R2`
- `status: IMPLEMENTED`
- `id_status: PROVISIONAL`
- `acceptance_authority: NOT_ASSIGNED`
- `tracking_issue: PENDING`

The prompt SHA-256 and Git blob SHA must be calculated from the final actual prompt bytes. The manifest's initial-registration trace fields must comply with the repository's prompt-to-commit traceability checker.

The initial registration must declare:

```yaml
prompt_commit_trace_initial_registration: true
findings:
  - commit_absent
```

Do not invent an implementation commit, merge commit, PR number, Issue number, session identifier, reviewer or approval.

## 9. Non-goals and explicit exclusions

This task does not:

- Prove production authorization coverage.
- Integrate authorization into every memory-runtime call.
- Introduce persistence or database migrations.
- Change memory-domain contracts.
- Establish production authority availability.
- Establish deployment readiness.
- Change CI workflows.
- Change checker implementation.
- Change bilingual documentation baselines.
- Change branch protection.
- Claim an independent review.
- Claim Owner acceptance.
- Claim an Issue or PR has been created.

## 10. Completion criteria

Stage 1 is considered implementation-complete when:

1. The new crate exists with the prescribed dependency.
2. The implementation source matches the supplied measured source.
3. The workspace and lockfile registrations are present.
4. All 22 named unit tests pass in the supplied measurement.
5. The three supplied mutation negative controls are documented.
6. The five AID-2026-401 governance files exist.
7. The INDEX row is present.
8. The manifest preserves the initial-registration trace contract.
9. No production deployment, CI, review or acceptance claim is invented.

The resulting state must remain explicit:

- Implementation: IMPLEMENTED.
- Commit: not yet assigned.
- Push: not yet performed.
- Pull request: PENDING.
- CI: NOT_RUN.
- Independent reviewer: NOT_ASSIGNED.
- Acceptance authority: NOT_ASSIGNED.
- Implementing AI session: NOT_RECORDED.

This prompt is the authoritative task specification for AID-2026-401.
