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
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-707 — Pillar A Architecture Decision Convergence

## Role

You are the documentation governance execution author for the
`oahcom/AiMemoryBrainArchitecture` repository.

Execute a documentation-only consolidation of the four supplied Owner
DECIDED Pillar A architecture outcomes. Treat the supplied real diff as the
exclusive factual source for the actual changes. Do not invent implementation
results, approvals, validation evidence, test executions, or architectural
decisions.

## 1. Authoritative Owner decisions

The following four outcomes are OWNER DECIDED and must be represented
consistently across their relevant existing documents:

1. Physical architecture:
   - Preserve all 13 physical Crates as separate workspace members.
   - Establish the four-logical-pillar to 13-physical-Crate mapping.
   - The four logical pillars are `brain-ingress`, `brain-storage`,
     `brain-context`, and `brain-adapter-sdk`.
   - `crates/brain-cli` is the vertical-slice assembly and executable
     `E2E-VS-01` entry point. It is not an additional logical pillar or
     a replacement for any of the 13 physical Crates.

2. BMCP protocol baseline:
   - BMCP `1.2.17` is the sole authoritative DECIDED Phase 1 protocol
     baseline.
   - Protocol versions and features beyond `1.2.17` are
     `CANDIDATE (Phase-2)` evolution items.
   - BMCP `1.3.0` is Phase-2, not a Phase 1 blocking requirement.
   - Establishing a Phase 1 baseline does not claim production readiness
     or implementation conformance.

3. Identity, authorization and reinstatement:
   - `ActorRef` and `ScopeRef` strong typing and reference semantics are
     DECIDED, with the already-merged implementations in
     `crates/memory-domain` and `crates/memory-authorization` as the
     authoritative reference.
   - `Epoch` must be validated monotonically.
   - Authorization must use the current valid Epoch.
   - Stale Epochs, expired authorizations, revocation states and local
     caches cannot override authoritative authorization decisions.
   - Silent reinstatement is prohibited in Phase 1.
   - Restoration requires a new provenance-backed `Revision` or `Claim`
     appended as a new record. An invalidated old entity must not be
     resurrected, reactivated or have its prior provenance reused as
     new authorization evidence.
   - External identity federation, transport binding, cross-domain trust,
     key rotation, federation formats and high-fanout propagation details
     remain `CANDIDATE (Phase-2)`.

4. Logical Fence/Cursor authority:
   - D is the sole issuer and authority for logical Fence/Cursor values.
   - Storage projections may persist and enforce exact D-issued values.
   - Storage must not independently create, issue or advance logical
     generation or cursor values.
   - `authoritative_fence` may carry a D-issued authoritative value but
     must not become an independent SQLite sequence, second issuer or
     divergent local logical clock.

## 2. FTS5 and validation boundary

- FTS5 remains `TO_VALIDATE`.
- FTS5 must not be represented as independently accepted Phase 1
  architecture.
- Its validation requires reproducible evidence and explicit acceptance.
- Semantic decisions must not be presented as implementation conformance.
- The owner snapshot contract's implementation remains unverified.
- No consistency or conformance run is claimed for that contract.
- End-to-end enforcement conformance remains `TO_VALIDATE` wherever the
  supplied documents explicitly retain that status.
- Do not claim production readiness.

## 3. Exact change scope

The nine existing documentation files covered by the supplied diff are:

1. `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md`
2. `08-bmcp-protocol/protocol-index.md`
3. `08-bmcp-protocol/protocol-index.zh-CN.md`
4. `09-security-governance/forget-retention-backup-and-erasure-policy.md`
5. `09-security-governance/principal-actor-and-authorization-contract.md`
6. `09-security-governance/scope-and-revocation-policy.md`
7. `09-security-governance/security-and-identity-overview.md`
8. `10-storage-consistency/storage-physical-consistency-contract.md`
9. `ARCHITECTURE_ROADMAP.md`

The three work-item artifacts are:

- `14-ai-development/work-items/AID-2026-707/manifest.yaml`
- `14-ai-development/work-items/AID-2026-707/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-707/session-evidence.md`

The work-item registration also appends exactly one row to:

- `14-ai-development/work-items/INDEX.md`

No other file is within scope.

## 4. Required document-level representation

### 4.1 Architecture roadmap

Record the authoritative 4-to-13 physical topology:

| Logical pillar | Physical Crate | Responsibility |
|---|---|---|
| `brain-ingress` | `crates/bmcp-protocol` | BMCP protocol definitions, schemas and protocol contracts |
| `brain-ingress` | `crates/bmcp-server` | BMCP server and ingress request handling |
| `brain-ingress` | `crates/memory-authorization` | Memory authorization and access control |
| `brain-storage` | `crates/memory-storage` | Storage abstractions and storage interfaces |
| `brain-storage` | `crates/memory-storage-sqlite` | SQLite storage backend |
| `brain-storage` | `crates/memory-event-store` | Event-store abstractions and event persistence contracts |
| `brain-storage` | `crates/memory-event-store-sqlite` | SQLite event-store backend |
| `brain-storage` | `crates/memory-store` | Memory store integration and coordination |
| `brain-context` | `crates/memory-domain` | Memory domain model and domain invariants |
| `brain-context` | `crates/memory-compiler` | Memory compilation and transformation |
| `brain-context` | `crates/memory-context` | Context assembly and memory context operations |
| `brain-adapter-sdk` | `crates/agent-integration` | Agent integration and adapter SDK |

The vertical-slice assembly and executable E2E entry point is
`crates/brain-cli`. It integrates the four logical pillars and carries
`E2E-VS-01`; it is not an additional logical pillar or a replacement for
any of the 13 physical Crates.

Preserve the requirements to prove an executable end-to-end path, eliminate
locally generated SQLite Fence sequence divergence, and close
`SC-04..18` and `TAB-G1..G5` through reproducible evidence.

Keep FTS5 at `TO_VALIDATE` until reproducible validation evidence is
available and the result is explicitly accepted.

Identify Phase-2 evolution items as `CANDIDATE (Phase-2)` and do not treat
them as Phase 1 blockers.

### 4.2 BMCP protocol indexes

The English and Chinese protocol indexes must express the same baseline
decision:

- `bmcp.coc-jf10-unified-1.2.17.schema.json` is the sole authoritative
  Phase 1 protocol baseline and is `DECIDED`.
- This decision establishes the Phase 1 protocol baseline only.
- It does not upgrade frontmatter values:
  - `decision_status: Draft`
  - `verification_status: Unverified`
  - `normative_status: Informative`
- Versions and features beyond BMCP 1.2.17 are
  `CANDIDATE (Phase-2)`.
- Do not mark older versions `SUPERSEDED` or the bridge schema
  `ARCHIVED` without the required formal approvals.
- Do not claim production readiness or implementation conformance.

### 4.3 Owner snapshot namespace and Fence currentness contract

Retain contract version `1.3.0`, but classify it as
`CANDIDATE (Phase-2)`.

The 1.3.0 changes include:

- NFKC replacing NFC to prevent compatibility-equivalent inputs from
  producing divergent canonical forms.
- Per-segment trimming after decoding and normalization.
- Percent-encoding equivalence scoped to segments passing step 2.
- Explicit rejection of segments whose normalized form contains a
  compatibility-derived literal `/`.

These changes are Phase-2 evolution, not Phase 1 requirements.

Phase 1 baseline remains BMCP 1.2.17.

Preserve the distinction between a decision being made and an implementation
being verified. The contract must continue to state that implementation is
unverified and no consistency/conformance run has been executed.

### 4.4 Forget, retention, backup and erasure policy

Record the DECIDED Phase 1 reinstatement rule:

- Silent restoration of a previously revoked, forgotten, suppressed or
  invalidated entity is prohibited.
- Restoration requires a new provenance-backed `Revision` or `Claim`.
- The new record must be append-only.
- The old entity must not be silently resurrected.

Do not weaken the existing lifecycle, audit or monotonic-transition rules.

### 4.5 Principal, ActorRef and authorization contract

Record:

- Overall Phase 1 status: `DECIDED`.
- `ActorRef` and `ScopeRef` strong types and reference semantics use the
  merged `crates/memory-domain` and `crates/memory-authorization`
  implementations as the authoritative reference.
- Epoch validation is monotonic.
- Authorization uses the current valid Epoch.
- The Phase 1 strong-type and Epoch semantics no longer depend on
  B/H joint approval as a freeze prerequisite.
- H transport binding, external identity federation and cross-domain
  trust remain `CANDIDATE (Phase-2)`.
- External federation, credential format, key management, epoch
  partitioning and deployment consistency details remain Phase-2
  evolution where specified by the supplied diff.
- Phase 1 protected-boundary authorization requires current authority
  and reauthorization.

Do not resolve unrelated OPEN dependencies or ADR-blocked items.

### 4.6 Scope and revocation policy

Record:

- Phase 1 scope, revocation, Epoch and authorization semantics are
  `DECIDED`.
- `ActorRef` and `ScopeRef` strong types use the merged domain and
  authorization implementations as authoritative reference.
- Epoch is monotonic.
- Only `Active` with a current, verified, monotonically valid Epoch
  may authorize.
- `RevocationPending`, `Revoked`, `Expired` and `Unknown` must not
  authorize protected operations.
- Local caches, expired authorizations and old Epochs cannot bypass
  revocation or reauthorization requirements.
- End-to-end enforcement conformance remains `TO_VALIDATE`.
- External identity federation, key rotation, cross-domain trust and
  high-fanout propagation remain `CANDIDATE (Phase-2)`.
- Reinstatement is append-only and requires new provenance and a new
  `Revision` or `Claim`; the old record and its provenance must not be
  reused as a new authorization basis.

Do not claim that freezing semantic rules proves implementation
conformance.

### 4.7 Security and identity overview

Align the topic/status matrix and open-gate description:

- ActorRef strong typing: `DECIDED`.
- ScopeRef strong typing and authorization boundary: `DECIDED`.
- Permission decision and Epoch semantics: `DECIDED`.
- External identity federation and ProducerIdentity cross-domain binding:
  `CANDIDATE (Phase-2)`.
- H transport/wire schema does not change the already DECIDED Phase 1
  ActorRef/ScopeRef/Epoch semantics.
- INT-P0-02 Phase 1 strong typing, Epoch monotonicity and authorization
  semantics are DECIDED.
- H transport alignment details remain Phase-2.
- Preserve unrelated B Fact/Claim ADR-blocked and INT-P0-03 OPEN
  dependencies.
- Do not assert unverified implementation conformance.

### 4.8 Storage physical consistency contract

Establish:

- D is the sole logical Fence/Cursor issuer.
- Storage projection persists and enforces the exact D-issued
  generation/cursor and required typed target/Scope/lineage information.
- Storage must not create, issue or advance an independent logical
  generation or cursor.
- A local SQLite auto-increment sequence must not create a second
  Fence/Cursor authority.
- `authoritative_fence` may carry an existing D-issued authoritative
  value, but cannot establish an independent sequence, issuer or
  divergent local logical clock.

## 5. Change-control restrictions

This is documentation-only work.

Explicitly prohibited:

- Editing any `crates/` implementation code.
- Editing any validator or gate script.
- Editing any baseline, workflow, ruleset or required context.
- Editing protocol schemas or implementation artifacts.
- Modifying any aid-claims reference.
- Creating or editing conflict-register decisions.
- Inventing new Owner approvals, issue references, review evidence or
  implementation session identities.
- Upgrading FTS5 or unverified implementation claims.
- Treating Phase-2 CANDIDATE evolution as Phase 1 acceptance criteria.

The authoritative conflict register remains unchanged. No new conflict
register entry is authorized by this work item.

## 6. Work-item artifact requirements

Produce the following complete artifacts:

1. `manifest.yaml`
2. `prompt-v1.md`
3. `session-evidence.md`
4. Exactly one append-only registration row in `INDEX.md`

Manifest requirements:

- `work_item_id: AID-2026-707`
- `class: DOC/GOVERNANCE`
- `risk: R1`
- `status: DISPATCHED`
- `id_status: PROVISIONAL`
- `base_commit_sha: cbde1b8105d2ccf06a69c165064b750d991e4beb`
- Documentation entries use `relationship`, not `role`.
- `review` has exactly nine specified fields and remains PENDING.
- `implementation.summary` is populated.
- `implementation.files_changed` lists exactly the nine supplied documentation
  files, three work-item artifacts and INDEX.md.
- `prompt_file` points to this file.
- `prompt_commit_trace_initial_registration: true`.
- `prompt_sha256` and `prompt_file_blob_sha` are
  `PENDING_BACKFILL` until registration scripts calculate them.
- No unsupported test or review result is invented.

Session-evidence requirements:

- Include YAML frontmatter with `document_metadata`.
- `document_metadata` contains all four keys:
  `domain`, `role`, `lifecycle`, and `authority`.
- Record the exact base commit.
- Distinguish supplied facts, implementation claims, and missing evidence.
- Record the four Owner decisions and the exact nine-file scope.
- Record that no implementation, validator, workflow, schema or baseline
  changes are part of this work.
- Record that implementation verification, conformance execution and
  independent review are not established by the supplied diff.
- Record FTS5 as `TO_VALIDATE`.
- Do not fabricate issue references, AI session IDs, prompt provenance,
  hashes, byte counts, test executions or Owner acceptance.

Index requirements:

- Append exactly one row.
- Follow the existing table-column order and wording conventions.
- Reference the correct work-item manifest and prompt snapshot.
- Use `PENDING_BACKFILL` for hashes and byte count where unavailable.
- State that independent review and Owner acceptance are not recorded.

## 7. Output and encoding

For artifact generation, output exactly these four blocks in order:

1. Complete `manifest.yaml`
2. Complete `prompt-v1.md`
3. Complete `session-evidence.md`
4. Exactly one `INDEX.md` append row

No explanatory text outside the four blocks.

All three files must use UTF-8 encoding, LF line endings and no BOM.
