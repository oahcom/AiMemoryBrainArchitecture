---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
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

# M17 — Engineering Decision Register

## 1. Purpose and interpretation

This register provides navigation and status summaries for engineering decision records under `13-engineering-decisions/`. It helps readers locate records, understand their current status, and identify unresolved qualifications.

This register is a non-normative index. It does not replace any source record, independently approve a decision, or change the authority of a source record. If this register conflicts with a source record, the source record prevails; the register must be corrected through a separate change.

The candidate status and Owner-approval boundary for the ten core ADRs are defined once in §6.

## 2. Status vocabulary

| Status | Meaning |
|---|---|
| `DECIDED` | A decision has been made within the scope expressly qualified in that record; it must not be expanded into implementation approval beyond that scope. |
| `RECOMMENDED` | A recommendation has been made, but the recommendation itself is not formal approval or normative adoption. |
| `CANDIDATE` | An option remains under evaluation or awaits validation and must not be treated as an adopted design. |
| `BLOCKED` | The matter cannot be closed because necessary evidence, review, acceptance, or another prerequisite is missing. |
| `OPEN` | The question remains unresolved and there is insufficient basis for a final decision. |
| `SUPERSEDED` | An explicit later record has replaced it; the historical record may remain for audit and traceability. |
| `WITHDRAWN` | It has been withdrawn and must no longer be used as a current recommendation or effective decision. |
| `OUT_OF_SCOPE` | It is outside the scope expressly defined for that record or this partition. |
| `NOT_CREATED` | Indicates only that a planned record has not yet been created: no ADR body or ADR decision content currently exists for it. This is a record-existence status, not a decision-maturity status; it does not mean that a proposal has been made, reviewed, approved, or frozen. |

Relationship of `NOT_CREATED` to the existing status vocabulary:

- `NOT_CREATED` does not replace, upgrade, or reinterpret `DECIDED`, `RECOMMENDED`, `CANDIDATE`, `BLOCKED`, `OPEN`, `SUPERSEDED`, `WITHDRAWN`, or `OUT_OF_SCOPE`.
- `BLOCKED` describes an existing matter that cannot be completed because a prerequisite is missing; `OPEN` describes an existing unresolved question; `CANDIDATE` describes an existing candidate option. None accurately describes the fact that an ADR body does not yet exist.
- `NOT_CREATED` applies only to ADR entries that the blueprint explicitly requires to be created after Owner review but that do not currently exist. Any initial recommendation for such an ADR remains qualified by the blueprint and does not become a formal decision of the ADR through registration.
- `NOT_CREATED` does not mean that creation has been approved or scheduled, nor that any Owner review has been completed.

A record may contain multiple status qualifications. For example, a semantic principle may be `DECIDED` while its implementation algorithm remains `CANDIDATE`, or a cross-partition contract may remain `BLOCKED`. These qualifications must be preserved and must not be collapsed into a single completed status.

## 3. B-class decision records

Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`. This section indexes `B-DEC-001` through `B-DEC-012` and their statuses only; it does not reproduce the record. Each status is based on the corresponding decision entry's `Status` field in the source record; §3.1 preserves the specific semantic qualifications.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| B-DEC-001 | `DECIDED (semantic principle); CANDIDATE (implementation ID algorithm)` | B | The semantic principle is decided; the concrete implementation ID algorithm remains a candidate. | `INDEX_ONLY` |
| B-DEC-002 | `CANDIDATE` | B | The decision topic remains a candidate and has not reached a final conclusion that can be treated as adopted. | `INDEX_ONLY` |
| B-DEC-003 | `DECIDED` | B | A decision has been made within the decision scope expressly qualified by the record. | `INDEX_ONLY` |
| B-DEC-004 | `BLOCKED / OPEN` | B | The source Status is `BLOCKING / OPEN`; this register normalizes `BLOCKING` to `BLOCKED` under its index vocabulary and retains the source's `OPEN` verbatim. Thus, `BLOCKED / OPEN` is the register's normalized display, not the source's verbatim status. The current B-preferred Option A is only a `CANDIDATE` and has no formal Architecture Governance approval; no option is decided, accepted, or schema-frozen. | `INDEX_ONLY` |
| B-DEC-005 | `DECIDED (semantic distinctions); OPEN (identity granularity)` | B | The semantic distinctions among Source, Evidence, and Provenance are decided; the independent identity granularity of each Source/Provenance edge remains unresolved. | `INDEX_ONLY` |
| B-DEC-006 | `CANDIDATE (recommendation); OPEN (exact schema/authority)` | B | Preserve the distinctions among Event, Observed, Recorded, Valid, and Transaction time; selective bitemporal capability is a candidate recommendation only, not a recommendation for universal bitemporal fields. The exact schema and its authority remain unresolved. | `INDEX_ONLY` |
| B-DEC-007 | `RECOMMENDED` | B | The record makes a recommendation; the recommendation is not formal approval or normative adoption. | `INDEX_ONLY` |
| B-DEC-008 | `RECOMMENDED` | B | The record makes a recommendation; the recommendation is not formal approval or normative adoption. | `INDEX_ONLY` |
| B-DEC-009 | `DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract)` | B | The semantic distinctions are decided; the exact Applied/JF-10 contract remains blocked. | `INDEX_ONLY` |
| B-DEC-010 | `DECIDED (semantic split); OPEN (global completion and physical proof)` | B | The semantic distinctions among Forget, Forgotten, Deleted, and Purged are decided; global completion status and physical purge evidence remain unresolved. | `INDEX_ONLY` |
| B-DEC-011 | `DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence)` | B | The B-delegated L1/L2 semantic boundary is decided; joint Storage acceptance, a fresh A review, and L4 evidence remain blocking conditions. | `INDEX_ONLY` |
| B-DEC-012 | `CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress)` | B | The semantic boundary remains a candidate/recommended direction; production cryptography, trust, and ingress conditions remain blocked. | `INDEX_ONLY` |

### 3.1 Qualifications

**B-DEC-001**

The semantic principle is decided in the source record. The concrete implementation ID algorithm remains a candidate.

**B-DEC-002**

Typed reference distinctions are proposed for canonical adoption. Existing delegated technical evidence does not establish new B Owner acceptance.

**B-DEC-003**

The separation of epistemic status from lifecycle is decided in the source.

**B-DEC-004**

Fact/Claim identity remains blocked. The current B-preferred Option A is a candidate, not an approved architecture. Formal Architecture Governance approval remains absent. The Status field in the source `domain-model-decision-record.md` is verbatim `BLOCKING / OPEN`; this register normalizes `BLOCKING` to `BLOCKED` under its index vocabulary and retains `OPEN` verbatim. The register value `BLOCKED / OPEN` must therefore not be read as the source's verbatim status.

**B-DEC-005**

The distinction between Source, Evidence, and Provenance is decided. The independent identity granularity of every Source/Provenance edge remains open.

**B-DEC-006**

Temporal distinctions are retained as a recommendation. The exact schema and its authority remain open.

**B-DEC-007**

The recommendation is not a formally approved universal Event Sourcing architecture.

**B-DEC-008**

The recommendation is not approval of a graph database or ontology.

**B-DEC-009**

Semantic distinctions are decided in the source record. The exact Applied/JF-10 contract remains blocked.

**B-DEC-010**

The semantic distinction between Forget, Forgotten, Deleted, and Purged is decided. Global completion and physical purge evidence remain open.

**B-DEC-011**

B's delegated technical approval contains explicit clarifications. Storage v3.2.11 has not been jointly accepted or frozen. Fresh A review and L4 evidence remain required.

**B-DEC-012**

The semantic boundary remains a candidate/recommended direction. Production crypto, trust, and ingress remain blocked.

## 4. B-class Fact/Claim identity record

Source record: `13-engineering-decisions/domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`. This section indexes that record's identity status and qualifications only; its status is based on the ADR `Status` field, and the relationship between Option A and C2/Option B follows the source record's supersession notice.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | `BLOCKED` | B | Fact/Claim identity record. Option A remains a candidate and has not become a decided, accepted, or frozen pattern. C2/Option B is no longer the current B-preferred candidate; this record does not constitute a new ruling on its formal supersession. | `INDEX_ONLY` |

### 4.1 Qualifications

The recorded source status is:

`DECISION REQUEST / CANDIDATE — NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN`.

The current recommendation is Option A — a separate Fact attestation object and Claim proposition thread. Its recommendation status is `CANDIDATE / NOT APPROVED`.

The historical recommendation is C2 / Option B — Fact as a qualified Claim. Its `SUPERSEDED` relationship applies only to its status as the current B-preferred candidate; it does not mean that the entire ADR is superseded.

No Fact/Claim schema freeze is authorized by this register. The Fact/Claim identity record remains `BLOCKED`; registration of the core ADRs in this section does not change that status or its qualifications.

## 5. C-class decision records

Source record: `13-engineering-decisions/technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`. This section indexes `C-DEC-001` through `C-DEC-006` and their statuses only.

| ID | Status | Partition | Topic and qualification | Disposition |
|---|---|---|---|---|
| C-DEC-001 | `DECIDED (boundary principle; based on existing main C overview and responsibility matrix)` | C | Agent Runtime is outside Brain's canonical domain authority boundary; Brain retains canonical Memory authority. | `INDEX_ONLY` |
| C-DEC-002 | `DECIDED (B epistemic distinctions + C boundary); OPEN (exact pipeline)` | C | Model output is untrusted candidate data. Generation does not establish truth, verification, or canonical status; validation/provenance and D/E rules remain mandatory, while the exact pipeline remains open. | `INDEX_ONLY` |
| C-DEC-003 | `CANDIDATE (exact joint adoption OPEN)` | C | Preserve the C Provider Handoff Outcome algebra: `HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`; exact joint adoption remains open. | `INDEX_ONLY` |
| C-DEC-004 | `CANDIDATE` | C | Layered Provider Capability Registry remains a candidate and is not an approved implementation contract. | `INDEX_ONLY` |
| C-DEC-005 | `CANDIDATE (A topology remains unapproved)` | C | Modular Integration Layer, not distributed services; A topology approval remains outstanding. It is a distinct record from blueprint TEC-016 Deployment; the two must not substitute for one another, and each retains the scope and status established by its own source. | `INDEX_ONLY` |
| C-DEC-006 | `CANDIDATE` | C | Use OTel trace context with W3C Trace Context propagation for causal observability; I is responsible for audit and authorization evidence. | `INDEX_ONLY` |

### 5.1 Phase 1 Owner rulings (2026-12-01)

The following five records index explicit Owner decisions with bounded scope. They do not enlarge the decisions beyond their stated scope and do not constitute evidence that implementation or validation has completed.

| ID | Status | Partition | Decision, scope qualification and evidence anchor | Phase | Review condition | Disposition |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED (Reference Workspace Inventory Only)` | C / Architecture | Retain all existing 14 physical Cargo crates without destructive consolidation. Map the four logical pillars to the 12 responsibility crates and list `crates/brain-cli` separately as the `E2E-VS-01` vertical-slice assembly entry. **Pure-Architecture Boundary Qualification (`#3141`)**: Per `ARCHITECTURE_ROADMAP.md` §0/§1.4 (`FC-3`) and `01-system-architecture/system-boundaries.md` §3.5, `crates/**` has zero architectural authority; this entry records only the Phase-1 reference Rust workspace inventory (14 `crates/*` directories + `benchmarks/brain-bench`) and imposes no normative constraint on pure-architecture logical layers. Evidence: `ARCHITECTURE_ROADMAP.md`; `#1988`, `#2001`, `#2043`. | Phase 1 | Recheck that pure-architecture specifications are not reverse-constrained by physical crate topology; any reference-workspace topology change requires a separate ruling. | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` is the sole `DECIDED` protocol baseline for Phase 1. This decision governs Phase 1 protocol freeze and consistency; it does not adopt protocol capabilities beyond that version. Evidence: `#2062`, `#1999`, `#2022`. | Phase 1 | Recheck that protocol gates, baseline references, and related documents point to BMCP `1.2.17`; changing the baseline requires a new explicit Owner decision. | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` features beyond `1.2.17` are classified as Phase 2 evolution items and MUST NOT block Phase 1 freeze or integration. This changes phase assignment only; it does not pre-approve the final design of any `1.3.0` feature. Evidence: `#2062`, `#1999`, `#2022`. | Phase 2 | Recheck that Phase 1 documents, gates, and acceptance criteria do not make `1.3.0` features prerequisites; Phase 2 features require separate review and decision. | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED (Pure-Arch Semantics; Crate Ref Non-Normative)` | C / Security & Identity | Silent reinstatement is prohibited in Phase 1. Any restoration MUST be appended as a new Revision/Claim with new provenance, preserving append-only history. Normative authority for `ActorRef`, `ScopeRef`, and monotonic `PermissionEpoch` resides in `02-domain-model/`, `09-security-governance/`, and `01-system-architecture/governance/TYPE_OWNERSHIP.md` (`R09`); `crates/memory-domain` and `crates/memory-authorization` serve only as Phase-1 reference implementation anchors with zero architectural authority. External federation and key-rotation details are excluded from this scope. Evidence: `#2022`; `01-system-architecture/governance/TYPE_OWNERSHIP.md`. | Phase 1 | Recheck that reinstatement cannot reactivate or rewrite the revoked Revision/Claim and that identity, Scope, and Epoch semantics align with `TYPE_OWNERSHIP.md`; federation and key rotation are reviewed separately as Phase 2 work. | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | Storage authority | D is the sole logical Fence/Cursor issuer. Local SQLite AUTOINCREMENT sequences, implicit rowids, and other storage-local monotonic counters MUST NOT create competing logical issuance authority. Storage only persists and enforces D-issued values. FTS5 remains an external-content index candidate with `TO_VALIDATE` status until all mandatory promotion conditions pass. Here, `TO_VALIDATE` qualifies the specific external-content index implementation and its promotion; it does not change the `DECIDED / FROZEN` status of lexical search engine selection in the blueprint's initial recommendation table for ADR-TEC-003. That status applies only to the implementation choice for the initial E2E-VS-01 prototype and does not freeze production index selection. These are different scopes. Decision source: Owner Ruling 2026-12-01 §4; authoritative contract records: `storage-physical-consistency-contract.md` §6.4 Entry 1 and Entry 2. Historical reference: #2022. Implementation evidence is tracked separately and must not be inferred from this decision record or its historical references. | Architecture governance | Applicable checkpoint and evidence requirements remain independently enforceable; FTS5 promotion requires all mandatory conditions to pass. | Owner ruling reference; no independent implementation or evidence acceptance. |

**INDEX_ONLY authority and evidence clarification**

`INDEX_ONLY` records are navigational references, not independent Owner rulings. The authoritative decision source and its implementation/evidence references MUST be distinguished. Historical issue or PR references MUST NOT be represented as the source of a later Owner ruling. An `INDEX_ONLY` record does not establish implementation conformance, checkpoint closure, or evidence acceptance.

### 5.2 Qualifications

C-DEC-001 records the boundary principle that Agent Runtime remains outside Brain's canonical domain authority boundary.

C-DEC-002 records that model output is untrusted candidate data. The exact pipeline remains open.

C-DEC-003 retains a five-state Provider Handoff candidate:

`HANDOFF_ACCEPTED`, `HANDOFF_REJECTED`, `NOT_INVOKED`, `UNKNOWN`, and `IN_DOUBT`.

Exact joint adoption remains open.

C-DEC-004 proposes a layered Provider Capability Registry. It is not an approved implementation contract.

C-DEC-005 proposes a modular integration layer in a local-first modular monolith. This wording is directly supported by the C-DEC-005 source Decision: “modular logical layer in a local-first modular monolith; optional isolated inference process.” The item remains `CANDIDATE`, and A topology approval remains absent.

C-DEC-006 proposes OTel trace context with W3C Trace Context propagation for causal observability; I is responsible for audit and authorization evidence.

The following remain open in the source record:

- C crypto profile and I trust profile registration.
- H 1.2.15 validator/CI and Storage successor bundle.
- G Applied exact predicate and end-to-end acceptance.
- I tool permission/capability policy.
- Provider API version and SDK/license pins.
- Runtime repository and accountable engineering owner.

### 5.3 V3 Architecture Freeze Owner Sign-Off Decisions (`OD-01`–`OD-04`)

Source record: `13-engineering-decisions/architecture-freeze-v3-contract.en.md` §2 (Chinese mirror: `13-engineering-decisions/architecture-freeze-v3-contract.md` §2). The entries below index the four Owner sign-off decisions from the V3 freeze contract while preserving their historical version approval (`APR-2026-0008` / `APR-2026-0007`) and current revision `Under-Review / Pending-Reapproval` boundary; aligned with `C-DEC-007` / `FC-3` (14 workspace crates mapped across four logical pillars to 12 responsibility crates + `brain-cli` assembly entry, plus `benchmarks/brain-bench` as a test/benchmark member; `crates/**` has zero architectural authority over pure-architecture specifications).

| ID | Status | Partition | Decision summary and scope qualification | Disposition |
|---|---|---|---|---|
| OD-01 | `DECIDED (Historical APR-2026-0008; current revision Under-Review / Pending-Reapproval)` | Storage / Architecture | Single physical SQLite file `brain.sqlite` coordinated by one `SqliteUnitOfWork`; multi-file layout rejected for Phase 1; `benchmarks/brain-bench` is governed within the 14-crate (+ `brain-bench`) reference workspace and MUST NOT bypass `memory-runtime` to claim production safety. | `INDEX_ONLY` |
| OD-02 | `DECIDED (Historical APR-2026-0008; SLA values pending calibration)` | Security / Storage | Two-stage Forget SLA split (T1 online atomic suppression/invalidation + T2 async physical purge); plaintext SQLite claims at most **L3 SQLite Artifact Purge**, while L4 requires encryption plus key destruction; T1/T2 numeric bounds remain `[pending empirical calibration]`. | `INDEX_ONLY` |
| OD-03 | `DECIDED (Historical APR-2026-0008; tunable params pending calibration)` | Runtime / Context | `CachePolicy::Balanced` is confirmed as the default policy; `Ephemeral vs K-turn`, `ThinkingWindow.k`, `ProjectionThresholds`, and other tunable parameters remain `[pending empirical calibration]` via `benchmarks/brain-bench` / `#2184` Calibration Suite. | `INDEX_ONLY` |
| OD-04 | `DECIDED (Historical APR-2026-0008; Phase 2 features deferred)` | Domain / Protocol | Phase 1 adopts minimal time semantics and read-only BMCP; full bitemporal (`valid-time`/`system-time`) and BMCP write operations / multi-agent registry remain deferred behind Phase 2 gates. | `INDEX_ONLY` |

## 6. Core architecture ADR register

This register preserves the ten core architecture ADRs’ identifiers, topics, initial recommendations, and historical blueprint statuses; `ADR-TEC-*` and `TEC-0NN` are separate identifiers linked by topic only.

The blueprint source cited in this section is pinned to commit `40afc35eb83761aa0f64dac893198bb064542a49`; the Git blob SHA-1 for `13-engineering-decisions/technology-architecture-blueprint.md` at that commit is `19c469475875afcd9c32038ce037f697a5ee359e`. The cited locations are §15, the D/E/Storage atomic-contract qualification at line 90, the Fact/Claim restriction at line 91, and the initial-recommendation table at lines 643–660. This pin identifies the immutable source used by this register; it does not change the meaning or authority of that source text. To reproduce both the blob check and cited line numbers, run the following from the repository root. The command verifies the blob SHA-1 before printing the source lines:

```bash
set -eu
commit=40afc35eb83761aa0f64dac893198bb064542a49
path=13-engineering-decisions/technology-architecture-blueprint.md
expected=19c469475875afcd9c32038ce037f697a5ee359e
actual="$(git rev-parse "${commit}:${path}")"
test "$actual" = "$expected"
printf 'Verified blob SHA-1: %s\n' "$actual"
git show "${commit}:${path}" | nl -ba | sed -n '90,91p;643,660p'
```

The table preserves blueprint initial recommendations and historical qualifications; those statuses apply only to their original blueprint entries and do not change the authored ADRs’ candidate status.

| ID | Status | Partition | Topic and qualification (blueprint initial recommendation and status) | Disposition |
|---|---|---|---|---|
| [ADR-TEC-001](adr/ADR-TEC-001.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Primary transactional database and transaction model. Corresponding initial recommendations: SQLite + WAL for single-node prototype, status `CANDIDATE / TO_VALIDATE`; PostgreSQL evolution path for multi-writer/remote database, status `CANDIDATE`. These are blueprint initial recommendations, not decisions in a created ADR. (blueprint TEC-003, TEC-004) | `INDEX_ONLY` |
| [ADR-TEC-002](adr/ADR-TEC-002.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Canonical persistence, event/outbox, and blob storage layout. Corresponding initial recommendations: content-addressed local filesystem plus metadata, status `RECOMMENDED`; versioned SQL migrations and compatibility checks, status `RECOMMENDED`; transactional outbox plus durable DB-backed workers initially, status `CANDIDATE`. Blueprint line 90 separately records that the D/E/Storage atomic producer-admission, fence-installation, dependency-registration, and publication contract remains `OPEN` pending implementable operation semantics and tests; that item is not an initial recommendation for this ADR. (blueprint TEC-005, TEC-017, TEC-018) | `INDEX_ONLY` |
| [ADR-TEC-003](adr/ADR-TEC-003.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Lexical search engine selection. Corresponding initial recommendation: FTS5 first; Tantivy comparison, status `DECIDED / FROZEN`. This frozen status applies solely to the implementation choice for the initial E2E-VS-01 prototype; it does not establish a frozen technical baseline, mandate SQLite FTS5 for production, freeze the indexing architecture, or approve any final index technology. Production index selection remains subject to explicit technical evaluation, performance evidence, operational requirements, and applicable Owner acceptance and freeze gates. This status qualification is limited to the historical blueprint table entry and does not substitute for independent Owner review and freeze sign-off of the authored ADR. (blueprint §TEC-006, lines 805–809) | `INDEX_ONLY` |
| [ADR-TEC-004](adr/ADR-TEC-004.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Vector index and hybrid retrieval architecture. Corresponding initial recommendation: embedded ANN (e.g. usearch) versus sqlite-vec, status `OPEN`. (blueprint TEC-007) | `INDEX_ONLY` |
| [ADR-TEC-005](adr/ADR-TEC-005.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Embedding and reranker inference backend. The blueprint's initial-recommendation table provides a recommendation only for the Embedding inference item: ONNX Runtime where compatible artifacts exist, status `CANDIDATE`. The blueprint provides no separate initial recommendation for the reranker inference backend; this register does not add or infer one. (blueprint TEC-009) | `INDEX_ONLY` |
| [ADR-TEC-006](adr/ADR-TEC-006.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Local generative inference backend and GPU scheduling. Corresponding initial recommendation: llama.cpp-compatible backend, status `CANDIDATE`. (blueprint TEC-010) | `INDEX_ONLY` |
| [ADR-TEC-007](adr/ADR-TEC-007.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | BMCP encoding, transport, and schema compatibility. Corresponding initial recommendations: JSON initial candidate; binary alternative retained, status `OPEN / H-owned`; HTTP/local IPC adapter abstraction, status `OPEN / H-owned`. (blueprint TEC-012, TEC-013) | `INDEX_ONLY` |
| [ADR-TEC-008](adr/ADR-TEC-008.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Observability, audit, and diagnostics stack. The blueprint's initial-recommendation table provides a recommendation only for the Observability item: tracing + metrics facade; OpenTelemetry/Prometheus exporters, status `RECOMMENDED`. The blueprint provides no separate initial recommendation for audit or diagnostics; this register does not add or infer one. (blueprint TEC-014) | `INDEX_ONLY` |
| [ADR-TEC-009](adr/ADR-TEC-009.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Local deployment, process boundaries, and upgrade model. Corresponding initial recommendation: local modular monolith + optional inference worker, status `CANDIDATE`. This entry indexes blueprint TEC-016 Deployment; it is a distinct record from C-DEC-005, and the two must not substitute for one another. Each retains the scope and status established by its own source. (blueprint TEC-016) | `INDEX_ONLY` |
| [ADR-TEC-010](adr/ADR-TEC-010.en.md) | `CANDIDATE` | `13-engineering-decisions/adr/` | Backup, restore, encryption, and key management. The blueprint's initial-recommendation table includes a related secrets/crypto item: OS key store where available; vetted crypto libraries, status `OPEN / I-owned`. This initial recommendation covers only the secrets/crypto content expressly listed by the blueprint; the table provides no separate backup/restore initial recommendation, which this register does not invent or infer. (blueprint TEC-015) | `INDEX_ONLY` |

**Core ADR registration boundaries**

1. Section 15 of the blueprint's “create after Owner review” requirement governs the finalization and effectiveness of formal `ACCEPTED` / `FROZEN` ADRs: formal acceptance and freeze MUST occur only after the corresponding Owner review and mandatory prototype validation. Based on the ADR-completion work tracked by Issue #3142, an Owner-opened tracking issue, this PR drafts ten `PROPOSED` / `Draft` candidate baselines under `13-engineering-decisions/adr/` in advance to support Owner review; this section therefore registers them as `CANDIDATE`, not as accepted, approved, or frozen records. This PR does not modify the approved `technology-architecture-blueprint.md`.
2. Initial recommendations and statuses in lines 643–660 of the blueprint are recorded only as topic qualifications. `DECIDED`, `FROZEN`, `RECOMMENDED`, `CANDIDATE`, `OPEN`, and their ownership qualifications retain their original blueprint scope and are not expanded by this register.
3. The blueprint's initial-recommendation table provides no separate backup/restore recommendation for `ADR-TEC-010`. This register retains only the expressly listed secrets/crypto recommendation and does not infer a backup or restore design.
4. This section does not change the status of B's Fact/Claim identity record. `B-ADR-FACT-CLAIM-001` remains `BLOCKED`. The blueprint's line 91 qualification that the Fact/Claim ADR remains `ADR-BLOCKED` continues to apply: no schema or wire field depending on its unresolved choice may be frozen.

## 7. Cross-partition ADR index

The following entries belong to the `14-ai-development/adr/` partition. This table provides cross-partition navigation only; it does not modify their bodies, statuses, or governance effect.

| ID | Status | Owning partition | Topic | Disposition |
|---|---|---|---|---|
| ADR-RUN-001 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-002 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-003 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |
| ADR-RUN-004 | `CANDIDATE` | `14-ai-development/adr/` | Agent Runtime-related ADR. | `INDEX_ONLY` |

### 7.1 Original status preservation

ADR-RUN-001:

`PROPOSED — decision pending Owner, I/security and independent review`.

ADR-RUN-002:

`PROPOSED — decision pending`.

ADR-RUN-003:

`PROPOSED — decision pending`.

ADR-RUN-004:

`DRAFT — no independent Owner approval recorded`.

The register's `CANDIDATE` classification for these four entries is a normalized index classification, not a change to their original approval status.

ADR-RUN-004 retains its existing Draft metadata and Candidate canonical status.

No RUN decision is approved by this register.

## 8. Reading and interpretation limits

1. Statuses in this register summarize source-record statuses; they are not independent approvals or rulings.
2. `DECIDED` applies only to the decision scope expressly stated in its row.
3. `CANDIDATE`, `RECOMMENDED`, `OPEN`, or `BLOCKED` qualifications in the same row must not be omitted because a narrower aspect is `DECIDED`.
4. `NOT_CREATED` means only that the ADR body does not yet exist, as defined in §2.
5. `INDEX_ONLY` means that this register provides navigation only; it does not mean that the source file has been modified, approved, or reclassified.
6. For cross-partition ADRs, the source records and their governance processes under `14-ai-development/adr/` prevail.
7. When a source record changes, this register must be updated through a separate change, preserving row order, identifiers, and status qualifications between the Chinese and English versions.

## 9. Current register conclusion

This register indexes B-class decisions, the Fact/Claim identity record, C-class decisions, the core architecture ADRs (status and Owner-review boundary in §6), and cross-partition ADRs. `ADR-RUN-001`–`004` remain `CANDIDATE` under `14-ai-development/adr/` pending Owner adjudication.

This register does not elevate the authority of candidates or recommendations, treat blocked matters as completed, or establish a new supersession relationship for any source record.
