<escape>---
document_metadata:
  steward: "B-DOMAIN-MODEL"
  domain: domain-model
  role: decision-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes:
        - "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md"
      supersession_reason: "Successor register; the archived register stays byte-identical historical evidence."
      effective_date: "2026-12-06"
  authority:
    canonical_status: Candidate
    canonical_conflict_status: Under-Review
    normative_status: Informative
  bilingual_counterpart:
    source: "13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    en: "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
    mirrors:
      - "docs/en/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
      - "docs/zh-CN/13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register-successor.md"
---</escape>

# Domain Semantics Conflict Register — Successor

- Register: `DOMAIN-REALITY-001-B`
- Baseline branch: `docs/pure-arch-m07-domain-reality-001b`
- Baseline commit: `27a68094ffd335951c325d8d721563135b0d2c9d`
- Effective date: `2026-12-06`
- Status: Draft / Informative / Under-Review
- Steward: B-DOMAIN-MODEL

## 0. Supersession declaration and archive boundary

This successor register is the successor record for:

1. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md`
2. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`

**Supersession scope:** this document succeeds the prior register as the maintained B-domain conflict inventory and records the governance conflict introduced by the interaction between the historical-archive freeze and the M07 convergence target. It preserves all conflict identifiers and dispositions actually present in the pinned original register, and adds `B-CONFLICT-019`. It does not retroactively rewrite the prior register's conflict inventory or alter the companion ADR's decision status.

**Reason:** the pinned originals are historical evidence, while the M07 convergence work requires a successor register that can record the conflict between the historical archive policy and the intended convergence work without changing the frozen records themselves.

**Effective date:** `2026-12-06` is the effective date of this successor record as a documentary successor. It is not evidence that Architecture Governance has approved the proposed convergence, changed the DM-14 policy, or authorized modification of either frozen archive.

**Immutable archive declaration:** this successor does not modify, rewrite, reclassify, or change any byte or status of either frozen archive. The original register and original ADR remain immutable historical evidence, including their original wording, source fields, status values, and verification gaps. Any future change to their governance treatment requires the appropriate authority and a separately recorded decision; this successor is not such authorization.

### Baseline inventory fact

At baseline commit `27a68094ffd335951c325d8d721563135b0d2c9d`, the frozen conflict register contains `B-CONFLICT-001` through `B-CONFLICT-017`, and its own summary states `Total: 17`, `PENDING: 16`, and `MITIGATED: 1`.

`B-CONFLICT-018` does not exist in that frozen archive. Therefore this successor deliberately leaves identifier 018 absent and adds the already-assigned `B-CONFLICT-019`; it does not fabricate an archived 018 or invent an original disposition for it.

## 1. Disposition definitions and preservation rules

| Disposition | Meaning |
|---|---|
| `RESOLVED` | Both sides have been reconciled by the responsible authorities with exact-version evidence. |
| `PENDING` | The conflict remains open or awaits the minimum required decision/evidence. |
| `MITIGATED` | A bounded inconsistency has been corrected or contained, but broader acceptance or closure is not established. |
| `OUT-OF-SCOPE` | The item is explicitly outside this register's decision scope; its original status remains preserved. |

### Preservation rules

1. The identifiers `B-CONFLICT-001` through `B-CONFLICT-017` and their original `disposition` values are preserved exactly as recorded in the frozen baseline.
2. No original conflict is renumbered, deleted, promoted, downgraded, or silently reclassified.
3. The original `original_status`, `severity`, `owners`, `source_a`, `source_b`, `conflict_type`, conflict description, required decision, and gate statements are retained as historical source information.
4. A candidate, recommendation, delegated review, or successor document does not itself resolve a conflict.
5. `UNVERIFIED(<reason>)` source fields remain unverified. This successor does not infer line numbers from headings, commit references, summaries, or approximate document structure.
6. New conflict `B-CONFLICT-019` is additive and does not alter the disposition of any earlier conflict.

### Source-location rule

`source_a` and `source_b` identify the original conflicting artifacts by repository path and exact line range whenever those ranges have been retrieved from the pinned artifact. A Blob SHA, branch name, issue number, summary, or reference to another register does not substitute for an original source line range.

When the exact source line range has not been retrieved from the relevant pinned artifact, the field must use `UNVERIFIED(<reason>)`. No line number may be inferred or fabricated.

## 2. Preserved conflict inventory

### B-CONFLICT-001 — Fact / Claim conceptual identity

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E
- `source_a`: `UNVERIFIED(02-domain-model/domain-model-overview.md 的对应提交正文及精确行范围尚未读取)`
- `source_b`: `UNVERIFIED(02-domain-model/ADR-001-fact-claim-semantics.md、I-04/P-04 和双语指南的对应精确行范围尚未读取)`
- `conflict_type`: NORMATIVE_SEMANTIC_CONTRADICTION
- `disposition`: PENDING

**Conflict:**

The root domain overview describes Fact as a qualified Claim and labels the decision DECIDED. I-04/P-04 distinguish Fact and Claim as separate domain concepts. The bilingual guides preserve ADR-BLOCKED and prohibit downstream schema freeze.

**Required decision:**

B must provide an explicit canonical ADR. Architecture Governance must identify the authorized decision-maker and approve an exact option. D/E must review their consumer boundaries.

**Gate:** B2/B3 and dependent schema freeze remain blocked.

### B-CONFLICT-002 — Applied authority and evidence

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, D, G, H, I, Storage, A
- `source_a`: `UNVERIFIED(G Applied 契约及精确版本原文行号尚未读取)`
- `source_b`: `UNVERIFIED(C Final Request、H ACK 和 I Authorization 原文行号尚未读取)`
- `conflict_type`: AUTHORITY_AND_EVIDENCE_BOUNDARY
- `disposition`: PENDING

**Conflict:**

G owns Applied state. C supplies exact final-submit evidence. H handles transport and ACK. I authorization and D fencing are separate prerequisites. An Adapter ACK alone cannot establish Applied.

Historical Applied and current-use eligibility are separate. Deterministic test doubles do not establish production authority integration.

**Required decision:**

Require exact G predicate acceptance, C provider evidence, H wire/verification acceptance, I authorization integration, D fence semantics, Storage persistence and independent end-to-end evidence.

**Gate:** B3 and affected C/G/H production freeze remain blocked.

### B-CONFLICT-003 — Authorization commit versus Storage publication

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: I, D, Storage, C, A
- `source_a`: `UNVERIFIED(I JF-10/COMMIT_WON 契约的原始文件及行号尚未读取)`
- `source_b`: `UNVERIFIED(Storage VisibilityPointer/PublicationReceipt 契约的原始文件及行号尚未读取)`
- `conflict_type`: STATE_AND_TRANSACTION_SEMANTICS
- `disposition`: PENDING

**Conflict:**

I COMMIT_WON represents authorization ordering, not proof that Storage has published the committed record. Published requires the Storage-owned visibility and readback evidence.

**Required decision:**

Exact I protocol acceptance, named database engine/version, same-XID recovery, durable COC log, fault injection and independent readback.

**Gate:** B3/B4 and system freeze remain blocked.

### B-CONFLICT-004 — Canonical suppression versus global Forget

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: D, I, Storage, backup operators, F, G, H
- `source_a`: `UNVERIFIED(D CanonicalSuppressionComplete 原始契约及行号尚未读取)`
- `source_b`: `UNVERIFIED(I Global Forget、Storage 物理擦除及备份恢复契约原始行号尚未读取)`
- `conflict_type`: LIFECYCLE_AND_ERASURE_AUTHORITY
- `disposition`: PENDING

**Conflict:**

Canonical suppression is not equivalent to global Forget completion. I owns global target inventory and exception policy; Storage and backup operators own physical erasure and recovery evidence.

**Required decision:**

Closed target inventory, governance approvals, target-specific erasure proof and backup/restore evidence.

**Gate:** B3/B4 remain blocked for global Forget claims.

### B-CONFLICT-005 — Typed identity and scope hierarchy

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, I, A, G
- `source_a`: `UNVERIFIED(B typed identity and formal type confirmation source lines have not been retrieved)`
- `source_b`: `UNVERIFIED(I scope hierarchy, trust and registry authority source lines have not been retrieved)`
- `conflict_type`: TYPE_AND_AUTHORITY_BOUNDARY
- `disposition`: PENDING

**Conflict:**

PrincipalRef, ActorRef, ScopeRef and EnvironmentRef are distinct nominal types. B's semantic mapping and exact consumer acceptances do not establish a complete Tenant/Workspace/Project/Agent/Session/Environment hierarchy or complete I36 governance approval.

**Required decision:**

I/A must establish exact taxonomy, issuer authority, scope mappings and registry ownership.

**Gate:** Affected cross-scope contracts remain blocked.

### B-CONFLICT-006 — Claim identity across MemoryVersions

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, E, A
- `source_a`: `UNVERIFIED(02-domain-model/core-entities.md 中 claim_id 和 ClaimSnapshot 定义的精确行号尚未读取)`
- `source_b`: `UNVERIFIED(B 当前 Owner 详细 ADR、D Canonical Store 和 Memory Versioning 原始行号尚未读取)`
- `conflict_type`: ENTITY_IDENTITY_AND_VERSION_SEMANTICS
- `disposition`: PENDING

**Conflict:**

The legacy core schema declares a stable claim_id and embeds ClaimSnapshot in MemoryVersion, but the identity continuity rule is unresolved.

Current B Owner Option A proposes stable ClaimRef and immutable ClaimRevisionRef. D separately proposes stable Claim ID plus immutable ClaimRevision as its own candidate. D's candidate does not approve B's separate Fact/Claim Option A.

**Required decision:**

B/Architecture Governance must decide the Fact/Claim boundary. D must accept canonical identity allocation, revision persistence and commit semantics. E/F/G must accept their respective exact-revision consumption boundaries.

**Gate:** B2/B4 and dependent identity schema freeze remain blocked.

### B-CONFLICT-007 — Domain time versus transaction time

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, Storage, E
- `source_a`: `UNVERIFIED(B temporal semantics original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(D commit cursor and Storage transaction-time authority original clauses and exact lines not retrieved)`
- `conflict_type`: TEMPORAL_SEMANTIC_BOUNDARY
- `disposition`: PENDING

**Conflict:**

Occurred, Observed, Recorded and Valid Time are different temporal dimensions. D canonical commit cursor and Storage Transaction Time are operational axes. Record Time and Transaction Time authority, including fuzzy-time representation, are not fully bound.

**Required decision:**

B defines domain-time meaning; D defines canonical cursor; Storage defines commit-time authority; E defines source-time capture.

**Gate:** Dependent temporal query/schema freeze remains blocked.

### B-CONFLICT-008 — Session and Conversation identity

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, C, G, H, I
- `source_a`: `UNVERIFIED(B typed identity original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(C/G/H Session and Conversation consumer contracts and exact lines not retrieved)`
- `conflict_type`: ENTITY_IDENTITY_AND_REFERENCE_MAPPING
- `disposition`: PENDING

**Conflict:**

RuntimeSessionRef, Session ScopeRef, Conversation, Agent identity and Adapter/Runtime Instance are distinct concepts. Their exact canonical relationships and consumer mappings are not completely accepted.

**Required decision:**

C/G/H must pin their exact consumer contracts; B maintains nominal type boundaries; I confirms Principal binding.

**Gate:** Affected Session/Conversation contracts remain blocked.

### B-CONFLICT-009 — Provenance lineage and retention

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, E, D, I, Storage
- `source_a`: `UNVERIFIED(B relationships/provenance original source lines not retrieved)`
- `source_b`: `UNVERIFIED(E derivation, D Forget, I retention and Storage persistence original lines not retrieved)`
- `conflict_type`: PROVENANCE_AND_RETENTION_SEMANTICS
- `disposition`: PENDING

**Conflict:**

Provenance graph cycles, derivation-edge identity, lineage compaction and post-Forget metadata retention remain unresolved.

**Required decision:**

Define acyclic derivation constraints, permitted exceptions, non-recursive lineage proof and retention rules.

**Gate:** Dependent lineage and Forget implementation remains deferred.

### B-CONFLICT-010 — MemorySource entity versus association

- `original_status`: CANDIDATE
- `severity`: MEDIUM
- `owners`: B, D, E
- `source_a`: `UNVERIFIED(B core entities and relationships exact source lines not retrieved)`
- `source_b`: `UNVERIFIED(D canonical source authority and E ingestion contracts exact source lines not retrieved)`
- `conflict_type`: ENTITY_CLASSIFICATION
- `disposition`: PENDING

**Conflict:**

MemorySource is represented as an independently identified source association. Whether every source type requires a canonical Source entity with an independent lifecycle has not been demonstrated.

**Existing candidate:**

Use a typed association/value object by default. Promote Source to an entity only if an independent lifecycle, reference or access requirement is demonstrated.

**Required decision:**

B/D/E must provide exact use cases and ownership evidence.

### B-CONFLICT-011 — ContextVersion, Working Set and compiler input

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, G, F, E
- `source_a`: `UNVERIFIED(B shared vocabulary and relationship clauses exact lines not retrieved)`
- `source_b`: `UNVERIFIED(G Context, F Working Set and E compiler input exact lines not retrieved)`
- `conflict_type`: VERSION_AND_SNAPSHOT_SEMANTICS
- `disposition`: PENDING

**Conflict:**

ContextVersion, F Working Set and E frozen compiler input bundle are distinct objects. The exact relationship between ContextEntry identity, ChangeSet and Context Snapshot requires G's normative pin and consumer mapping.

**Required decision:**

G must define exact Context semantics; F/E must accept the pinned references. No scalar version aliases.

### B-CONFLICT-012 — Runtime implementation and conformance authority

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: Project Governance, A, B, C, D, E, F, G, H, I, Storage
- `source_a`: `UNVERIFIED(Responsibility matrix exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Implementation repository and Engineering Owner governance record exact lines not retrieved)`
- `conflict_type`: GOVERNANCE_AND_IMPLEMENTATION_AUTHORITY
- `disposition`: PENDING

**Conflict:**

The architecture repository does not establish a common executable implementation/conformance authority. A requires a designated implementation repository and accountable Engineering Owner.

**Required decision:**

Project Governance must name the implementation repository and testing authority.

**Gate:** Validation, Implementation and Production Ready claims remain prohibited without the required evidence.

### B-CONFLICT-013 — Authenticated ingress and replay

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, H, I, Storage, A
- `source_a`: `UNVERIFIED(C origin-signer/P0 exact source file and line ranges not retrieved)`
- `source_b`: `UNVERIFIED(H wire verification, I trust registration and Storage durable ingress/replay exact source lines not retrieved)`
- `conflict_type`: SECURITY_AUTHORITY_AND_DURABILITY_BOUNDARY
- `disposition`: PENDING

**Conflict:**

C owns origin signer/P0 semantics. H owns wire extraction and verification. I owns trust profile, issuer/key lifecycle and authorization. Storage owns durable authenticated ingress and replay.

The recorded H 1.2.14 outer-auth gate is reference orchestration rather than proof of complete production ingress. C signer profile and I trust registration are not established as approved production contracts. H executable verification and Storage durable replay remain separate evidence requirements.

**Required decision:**

Require exact C P0/signature profile, I registered trust/key policy, H executable verification/channel binding/replay, Storage durable acceptance/recovery, independent tests and fresh A review.

**Gate:** A/B affected release gates remain blocked.

### B-CONFLICT-014 — Physical serialization anchor

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, Storage, D, I, COC, E, F, A
- `source_a`: `UNVERIFIED(B nominal-type review exact original source lines not retrieved)`
- `source_b`: `UNVERIFIED(Storage topology ADR/manifest and D/I/C/COC counter contracts exact original lines not retrieved)`
- `conflict_type`: PHYSICAL_IMPLEMENTATION_AND_IDENTITY_BOUNDARY
- `disposition`: PENDING

**Conflict:**

The per-authority physical serialization anchor must remain distinct from BrainAuthorityRef, D Fence/Gate/Barrier generations, I PermissionEpoch, C Sequence, COC Position and XID.

B's type-boundary approval does not establish Storage physical implementation acceptance or L4 completion. E/F conditional acceptance does not substitute for Storage acceptance.

**Required decision:**

Keep the anchor as IMPLEMENTATION_DETAIL. Require exact Storage ADR acceptance, same-GID recovery, HA/restore and L4 evidence before physical freeze.

### B-CONFLICT-015 — Applied predicate versus Adapter ACK

- `original_status`: OPEN — clarification required
- `severity`: HIGH
- `owners`: A, G, C, H
- `source_a`: `UNVERIFIED(A architecture invariant I-10 exact original line not retrieved)`
- `source_b`: `UNVERIFIED(G Applied predicate, C Final Request evidence and H ACK boundary exact original lines not retrieved)`
- `conflict_type`: NORMATIVE_PREDICATE_AND_EVIDENCE_SUFFICIENCY
- `disposition`: PENDING

**Conflict:**

I-10 describes Context Delivery as Applied after explicit Adapter acknowledgement. G requires a complete per-request predicate and exact Final Request/Provider evidence. H ACK alone cannot establish Applied.

The wording can be reconciled if ACK is necessary but insufficient. This interpretation has not been established by an approved clarification.

**Required decision:**

A must explicitly clarify I-10 in its own authorized change. G remains the authority for the complete Applied predicate.

**Boundary:** This register does not authorize editing A's invariant.

### B-CONFLICT-016 — Bilingual semantic parity

- `original_status`: OPEN — B5 BLOCKED
- `severity`: HIGH
- `owners`: A, B
- `source_a`: `UNVERIFIED(A GOV-DOC-001 and I-23/I-24 exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Current B research package complete English/Chinese paired source lines not independently compared)`
- `conflict_type`: GOVERNANCE_AND_BILINGUAL_PARITY
- `disposition`: PENDING

**Conflict:**

The same-change-set bilingual requirement requires semantic parity, not merely bilingual headings or partial translation. The existing register identifies English-only or non-equivalent normative tables and sections as a B5 blocker.

**Required decision:**

Complete semantic parity for every affected file and stable identifier alignment; obtain A's exact-version validation.

### B-CONFLICT-017 — Storage manifest consistency

- `original_status`: CLOSED — manifest consistency level only
- `severity`: Original BLOCKING
- `owners`: Storage, D, A
- `source_a`: `UNVERIFIED(Storage/D Option A topology ADR Blob bb544ba2f346bdc130d524bd5c7310d86f367988; original path and line range not retrieved)`
- `source_b`: `UNVERIFIED(Storage v3.3.1 manifest Blob f6e61691ecdcfcbf1fb423cc45242868676ca925; original path and line range not retrieved)`
- `conflict_type`: MANIFEST_STATUS_AND_VERSION_PIN_INCONSISTENCY
- `disposition`: MITIGATED

**Original conflict:**

Storage v3.3.1 manifest described Option A as a conditional L1 candidate, while the Storage/D Option A topology ADR identified it as the normative v1 logical architecture, with L4 physical engine/deployment still OPEN.

**Recorded remediation:**

- Corrected successor: Storage v3.3.2 manifest, Blob `5c614375e10698e4931d83deb57d20321445e068`.
- Recorded A review: Phase 3.12.2, Blob `eb3c946065aff4fbc6d76f384402fb9f75fa32dc`.
- Recorded finding: ACCEPT AS A CONSISTENT EXACT-VERSION CANDIDATE MANIFEST WITH ENUMERATED RELEASE BLOCKERS.

**Closure boundary:**

The recorded closure applies only to manifest-consistency wording and the unsupported A-01–A-05 reference.

It does not establish:

1. Independent human Owner approval.
2. Global architecture acceptance.
3. Joint Storage acceptance.
4. L4 physical implementation completion.
5. Production authorization.
6. Acceptance of later successor artifacts not included in the pinned manifest.

**Disposition rationale:** MITIGATED preserves the original bounded closure while preventing it from being misrepresented as complete architecture acceptance.

## 3. New governance conflict

### B-CONFLICT-019 — DM-14 historical archive freeze versus M07 convergence target

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E, F, G, I, Storage, H
- `source_a`: `UNVERIFIED(scripts/check_document_management.py: HISTORICAL_ARCHIVE_INCLUDE contains 13-engineering-decisions/domain-model-research/**; DM-14 historical_archive_change_errors() enforces the historical-archive content freeze and rejects modified, deleted, renamed, and type-changed existing archive records; exact source line ranges are not recorded in this register)`
- `source_b`: `UNVERIFIED(13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md and 13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md are the two frozen target files; exact source line ranges are not recorded in this register)`
- `conflict_type`: governance-freeze-vs-convergence-target
- `disposition`: PENDING

**Conflict:**

The `HISTORICAL_ARCHIVE_INCLUDE` predicate in `scripts/check_document_management.py` includes `13-engineering-decisions/domain-model-research/**`. The DM-14 historical-archive content-freeze check allows new historical records to enter the archive but rejects changes to existing records, including modifications, deletions, renames, and file-type changes. The check is enforced for incremental changes and fails closed when the required Git history/diff cannot be verified.

The M07 convergence target requires successor documents that clarify and consolidate domain semantics represented by two existing historical records:

1. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-semantics-conflict-register.md`
2. `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`

The convergence goal and the archive-integrity rule therefore impose competing requirements if convergence is interpreted as editing, deleting, renaming, or changing the type of either frozen target. A successor document can record the proposed replacement scope, but the existence of a successor does not itself override DM-14 or grant authority to mutate the archive.

**Required minimum facts for adjudication:**

1. **Governance authority and supersession scope:** an explicit Architecture Governance decision identifying which portions, if any, of the two frozen records are to be superseded by successor documents, what remains authoritative historical evidence, and the exact effective date of the decision.
2. **B Owner approval:** an explicit B Owner decision approving the successor semantic model and its scope, with the exact artifact version and Blob SHA.
3. **Architecture Governance approval:** a named authorized decision-maker, recorded approval, approval timestamp, selected option, and any enumerated exceptions. An inferred approval, role simulation, silence, or candidate recommendation is insufficient.
4. **D acceptance:** exact-version acceptance of identity allocation, immutable revision persistence, commit semantics, and the relevant MemoryVersion reference boundary.
5. **E acceptance:** exact-version acceptance of compiler neutrality, extraction provenance, and Evidence/Provenance attachment to exact revisions.
6. **F acceptance:** exact-version acceptance of retrieval, deduplication, and ConflictSet consumption semantics.
7. **G acceptance:** exact-version acceptance of Context reference behavior and the exact identity/revision references consumed by Context.
8. **I acceptance:** exact-version acceptance of trust, issuer, authorization, and attestation authority boundaries.
9. **Storage acceptance:** exact-version acceptance of persistence, immutability, transaction, and recovery semantics affected by the successor model.
10. **H Wire conclusion:** an explicit H review stating whether the proposed semantic changes affect the Wire contract; if they do, the exact affected Wire version and acceptance must be recorded. If they do not, the no-Wire-impact conclusion must be explicit and pinned.
11. **A Pin and gate registration:** A must record the exact accepted source and mirror versions, their Blob SHAs, the approval evidence, the applicable contract pins, and the resulting gate status in the authoritative contract registry.

**Interim boundary:**

Until the above facts are recorded and the appropriate authority has adjudicated the conflict, both frozen originals remain byte-identical historical evidence. The successor register does not authorize modification of those files, does not declare the M07 semantic model approved, and does not imply that D/E/F/G/I/Storage/H or A has accepted any unpinned successor contract.

**Gate:** M07 convergence must use additive successor artifacts while the historical archive remains frozen. Any proposal to alter the two frozen targets requires explicit governance adjudication and an authorized change to the applicable freeze rule; it cannot be inferred from this register.

## 4. Conflict inventory summary

The frozen baseline contained 17 entries. This successor preserves their identifiers and dispositions and adds only `B-CONFLICT-019`. Identifier `B-CONFLICT-018` is absent because it does not exist in the frozen archive; the gap is intentional and is not filled by fabrication.

| ID | Original status | Severity | Disposition |
|---|---|---|---|
| B-CONFLICT-001 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-002 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-003 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-004 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-005 | OPEN | HIGH | PENDING |
| B-CONFLICT-006 | OPEN | HIGH | PENDING |
| B-CONFLICT-007 | OPEN | HIGH | PENDING |
| B-CONFLICT-008 | OPEN | HIGH | PENDING |
| B-CONFLICT-009 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-010 | CANDIDATE | MEDIUM | PENDING |
| B-CONFLICT-011 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-012 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-013 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-014 | OPEN | HIGH | PENDING |
| B-CONFLICT-015 | OPEN — clarification required | HIGH | PENDING |
| B-CONFLICT-016 | OPEN — B5 BLOCKED | HIGH | PENDING |
| B-CONFLICT-017 | CLOSED — manifest consistency level | Original BLOCKING | MITIGATED |
| B-CONFLICT-019 | OPEN | BLOCKING | PENDING |

### Disposition counts

- `RESOLVED`: 0
- `PENDING`: 17
- `MITIGATED`: 1
- `OUT-OF-SCOPE`: 0
- **Total: 18**

The 17 PENDING entries consist of the original 16 PENDING entries plus the new `B-CONFLICT-019`. The single MITIGATED entry is the original `B-CONFLICT-017`; its bounded manifest-consistency disposition is unchanged.

## 5. Conflict resolution protocol

1. Pin both conflicting artifacts by repository, branch/ref, path and Blob SHA.
2. Retrieve both complete source passages and record exact line ranges.
3. Identify the semantic or governance incompatibility rather than merely different wording.
4. Identify the unique authority responsible for each conflicting clause.
5. Record the affected contract, schema and architecture gate.
6. Preserve the safe interim behavior, normally fail closed or defer.
7. Obtain explicit Owner-authored decisions with exact versions and exceptions.
8. Update only B-owned synthesis. Never change another Owner's normative artifact.
9. Re-run bilingual parity and invariant validation.
10. Retain superseded evidence and record explicit supersession.
11. For a historical-archive conflict, separately establish whether the proposed work is additive or requires a formally approved change to the freeze rule. A successor relationship alone is not an exception.

## 6. Gate status

No claim is made that all blocking conflicts are closed.

- `B-CONFLICT-017` remains mitigated only at manifest-consistency level.
- `B-CONFLICT-001` and `B-CONFLICT-006` remain unresolved.
- The companion Fact/Claim ADR remains OPEN.
- `B-CONFLICT-019` remains PENDING until the governance, Owner acceptance, downstream exact-version acceptance, H Wire conclusion, and A registry-pin evidence listed above are available.
- B2/B3 remain NOT PASSED.
- B4 remains NOT READY.
- B5 remains BLOCKED pending bilingual parity.
- B6 remains subject to independent review.

This register records source-backed status and explicit verification gaps. It does not constitute independent human Owner acceptance, Architecture Governance approval, production authorization, or architecture freeze.
