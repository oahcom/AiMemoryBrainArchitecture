---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "The document records a DISPATCHED session and a PROVISIONAL ID status based on the user-supplied diff and Owner DECIDED outcomes. Independent verification, corrected-head CI, and final Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
    canonical_scope: "Session evidence for AID-2026-707, documenting the dispatched implementation session and its provisional identity status. Evidence is limited to the user-supplied diff and Owner DECIDED outcomes."
  steward: "Architecture Governance"
---

# AID-2026-707 — Session Evidence

## 1. Work item identity

| Field | Value |
|---|---|
| Work item | `AID-2026-707` |
| Title | Pillar A architecture decision convergence |
| Class | `DOC/GOVERNANCE` |
| Risk | `R1` |
| Status | `DISPATCHED` |
| ID status | `PROVISIONAL` |
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Base branch | `main` |
| Base commit | `cbde1b8105d2ccf06a69c165064b750d991e4beb` |
| Date | `2026-12-01` |
| Attribution | user-authorized operator (delegated by account owner) |

## 2. Evidence authority and limitations

The factual basis for this work item is the user-supplied real diff in the
work request and the four explicitly supplied Owner DECIDED outcomes.

The supplied diff identifies nine existing documentation files and their
specific modifications. It does not provide a merged commit SHA, resulting
Head SHA, executed CI output, independent review record, or Owner acceptance
record.

Accordingly:

- The supplied diff is the exclusive factual source for the documented
  changes.
- The supplied Owner outcomes are treated as DECIDED architectural inputs.
- No additional architectural decision is inferred.
- No implementation verification is inferred from documentation updates.
- No test, validator, workflow or conformance execution is claimed unless
  separately evidenced.
- The exact executing AI session identity is not recorded.
- Prompt provenance is not independently verified.
- Prompt SHA-256, blob SHA and byte count require registration-time
  backfill.
- Independent review remains pending.
- Owner acceptance is not recorded.

## 3. Four authoritative Owner decisions

### 3.1 Preserve 13 physical Crates and establish the 4-to-13 mapping

The architecture retains four logical pillars:

1. `brain-ingress`
2. `brain-storage`
3. `brain-context`
4. `brain-adapter-sdk`

The roadmap records the following physical mapping:

| Logical pillar | Physical Crate |
|---|---|
| `brain-ingress` | `crates/bmcp-protocol` |
| `brain-ingress` | `crates/bmcp-server` |
| `brain-ingress` | `crates/memory-authorization` |
| `brain-storage` | `crates/memory-storage` |
| `brain-storage` | `crates/memory-storage-sqlite` |
| `brain-storage` | `crates/memory-event-store` |
| `brain-storage` | `crates/memory-event-store-sqlite` |
| `brain-storage` | `crates/memory-store` |
| `brain-context` | `crates/memory-domain` |
| `brain-context` | `crates/memory-compiler` |
| `brain-context` | `crates/memory-context` |
| `brain-adapter-sdk` | `crates/agent-integration` |

These are the 12 pillar-mapped Crates. The 13th physical Crate,
`crates/brain-cli`, is the vertical-slice assembly and executable
`E2E-VS-01` entry point. It integrates the four logical pillars and is
not an additional logical pillar or a replacement for any of the
13 physical Crates.

The physical Crate topology remains authoritative. No Crate is removed,
merged or replaced by this documentation change.

The roadmap retains the requirement to prove an executable end-to-end
path, eliminate locally generated SQLite Fence sequence divergence, and
close `SC-04..18` and `TAB-G1..G5` through reproducible evidence.

FTS5 remains `TO_VALIDATE` pending reproducible validation evidence
and explicit acceptance.

### 3.2 Freeze BMCP 1.2.17 as the Phase 1 protocol baseline

The English and Chinese protocol indexes establish:

`bmcp.coc-jf10-unified-1.2.17.schema.json`

as the sole authoritative DECIDED Phase 1 BMCP protocol baseline.

The decision does not establish production readiness or implementation
conformance.

The protocol indexes retain their existing frontmatter metadata:

- `decision_status: Draft`
- `verification_status: Unverified`
- `normative_status: Informative`

Versions and features beyond BMCP 1.2.17 are classified as
`CANDIDATE (Phase-2)` and are not Phase 1 blocking requirements.

Older-version supersession and bridge-schema archival are not silently
approved by the baseline decision; their existing formal approval
requirements remain.

The owner snapshot contract continues to identify version 1.3.0, but
classifies it as `CANDIDATE (Phase-2)`.

The 1.3.0 NFKC normalization, post-decoding trimming, scoped
percent-encoding equivalence and normalized-slash rejection changes
are Phase-2 evolution items, not Phase 1 requirements.

That contract continues to state:

- Implementation is unverified.
- No consistency run has been executed.
- No conformance result is claimed.

### 3.3 Freeze Phase 1 identity, authorization and reinstatement semantics

The principal and authorization contract, scope and revocation policy,
security and identity overview, and forget/retention policy record the
following Phase 1 outcomes:

- `ActorRef` and `ScopeRef` use strong types.
- Their authoritative reference semantics are based on the already-merged
  implementations in `crates/memory-domain` and
  `crates/memory-authorization`.
- `Epoch` validation must be monotonic.
- Authorization must use the current valid Epoch.
- Old Epochs, expired authorization, revocation and local cached state
  cannot override authoritative authorization.
- `RevocationPending`, `Revoked`, `Expired` and `Unknown` cannot authorize
  protected operations.
- Recovery and reauthorization require the applicable authenticated
  resynchronization, current policy decision, invalidation and audit
  obligations.
- Phase 1 no longer requires B/H joint approval as a prerequisite for
  freezing the already-established strong-type and Epoch semantics.

External identity federation, H transport binding, external credential
federation formats, key management, cross-domain trust, epoch partitioning,
deployment consistency details and high-fanout propagation remain
`CANDIDATE (Phase-2)` where specified.

Silent reinstatement is prohibited in Phase 1.

Restoration requires a new provenance-backed `Revision` or `Claim`
recorded append-only. An invalidated or revoked old entity must not be
resurrected, reactivated or have its prior provenance reused as a new
authorization basis.

The scope and revocation policy explicitly retains end-to-end enforcement
conformance as `TO_VALIDATE`. Semantic freezing does not establish
implementation conformance.

### 3.4 D is the sole logical Fence/Cursor issuer

The storage physical consistency contract establishes D as the sole
issuer and authority for logical Fence/Cursor values.

Storage projections may:

- Persist exact D-issued generation and cursor values.
- Enforce those exact values.
- Retain the necessary typed target, Scope and lineage data.

Storage may not:

- Create an independent logical generation.
- Issue an independent logical cursor.
- Advance the logical generation or cursor.
- Establish a second Fence/Cursor authority.

The existing `authoritative_fence` storage-side representation may carry
a D-issued authoritative value. It must not become an independent SQLite
sequence, second issuer or divergent local logical clock.

## 4. Files covered by the supplied real diff

Exactly nine existing documentation files are identified as changed:

| # | File | Documented change |
|---|---|---|
| 1 | `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` | Reclassifies 1.3.0 as Phase-2 CANDIDATE and explicitly separates it from the BMCP 1.2.17 Phase 1 baseline; preserves implementation-unverified and conformance-unrun status. |
| 2 | `08-bmcp-protocol/protocol-index.md` | Establishes BMCP 1.2.17 as the sole authoritative DECIDED Phase 1 protocol baseline. |
| 3 | `08-bmcp-protocol/protocol-index.zh-CN.md` | Aligns the Chinese protocol index with the Phase 1 baseline decision and Phase-2 evolution boundary. |
| 4 | `09-security-governance/forget-retention-backup-and-erasure-policy.md` | Adds the DECIDED append-only reinstatement lifecycle disposition. |
| 5 | `09-security-governance/principal-actor-and-authorization-contract.md` | Freezes Phase 1 ActorRef, ScopeRef, Epoch and authorization semantics; separates Phase-2 transport and federation details. |
| 6 | `09-security-governance/scope-and-revocation-policy.md` | Freezes Phase 1 scope, revocation, Epoch and authorization semantics; records reinstatement prohibition and retains TO_VALIDATE enforcement status. |
| 7 | `09-security-governance/security-and-identity-overview.md` | Aligns identity, scope, Epoch and authorization statuses with the Phase 1 decisions and Phase-2 boundary. |
| 8 | `10-storage-consistency/storage-physical-consistency-contract.md` | Establishes D as the sole logical Fence/Cursor issuer and prohibits independent local SQLite sequencing. |
| 9 | `ARCHITECTURE_ROADMAP.md` | Establishes the four logical pillars, 13 physical Crates topology, executable assembly entry point and FTS5 validation boundary. |

## 5. Work-item artifacts and registration

The work-item package consists of:

1. `14-ai-development/work-items/AID-2026-707/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-707/prompt-v1.md`
3. `14-ai-development/work-items/AID-2026-707/session-evidence.md`

The registration operation appends exactly one row to:

`14-ai-development/work-items/INDEX.md`

Together with the nine existing documentation files, these are the
13 paths in the manifest's `implementation.files_changed` list.

## 6. Explicit non-changes

This work item is documentation-only.

The supplied diff does not change:

- Any file under `crates/`.
- Any Rust implementation or executable runtime behavior.
- Any validator or gate script.
- Any baseline artifact.
- Any workflow or ruleset.
- Any required CI context.
- Any protocol schema artifact.
- Any implementation-side authorization or Fence issuance logic.
- Any aid-claims reference.
- The authoritative conflict register.

No new conflict-register decision is created.

No validator behavior, branch protection, CI enforcement or runtime
contract enforcement is changed by this work item.

## 7. Validation and review evidence

| Evidence category | Recorded status |
|---|---|
| Supplied nine-file documentation diff | PROVIDED |
| Four Owner DECIDED outcomes | PROVIDED |
| Base commit | `cbde1b8105d2ccf06a69c165064b750d991e4beb` |
| Executing AI session identity | NOT_RECORDED |
| Prompt SHA-256 | PENDING_BACKFILL |
| Prompt byte count | PENDING_BACKFILL |
| Prompt file blob SHA | PENDING_BACKFILL |
| Prompt provenance | NOT_VERIFIED |
| Implementation verification | NOT_ESTABLISHED |
| Owner snapshot consistency/conformance run | NOT_RUN |
| FTS5 reproducible validation and acceptance | TO_VALIDATE |
| End-to-end enforcement conformance | TO_VALIDATE |
| Independent exact-Head review | PENDING |
| Reviewer identity | NOT_ASSIGNED |
| Reviewed base/head SHA | NOT_RECORDED |
| Owner acceptance | NOT_RECORDED |
| Exact-Head CI result | NOT_RECORDED |

No test or CI pass is claimed from the supplied diff.

## 8. Review disposition

**Status: DISPATCHED — independent review pending.**

The four Owner decisions are recorded as supplied. Their documentation
representation does not constitute a new Owner approval or a new
implementation acceptance.

An independent reviewer must inspect the exact resulting Head and verify:

1. All nine documentation changes match the supplied factual scope.
2. The four logical pillars and 13 physical Crates are represented
   consistently.
3. BMCP 1.2.17 is the sole DECIDED Phase 1 baseline.
4. BMCP 1.3.0 remains Phase-2 CANDIDATE.
5. ActorRef, ScopeRef, Epoch and authorization semantics are DECIDED
   without falsely upgrading implementation conformance.
6. Silent reinstatement remains prohibited and restoration is append-only.
7. D remains the sole logical Fence/Cursor issuer.
8. FTS5 remains TO_VALIDATE.
9. No prohibited implementation, validator, baseline, workflow, schema,
   required-context or aid-claims changes are introduced.
10. The manifest, prompt snapshot and INDEX registration are consistent.

No independent review completion, exact-Head CI result or additional
Owner acceptance is asserted by this evidence file.
