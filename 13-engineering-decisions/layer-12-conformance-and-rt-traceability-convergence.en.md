---
document_metadata:
  domain: architecture
  role: reference
  steward: "Architecture Governance"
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
        - "Issue #3112; source revision 0bca6b9d9d935734f4506f797cd6375e53abd03c; pure-architecture convergence only"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Converged Layer-12 acceptance index, deterministic verdict crosswalk, and item-by-item I-01..I-24 <-> RT-01..RT-20 bidirectional traceability (#3112); pinned to source blob 0bca6b9d9d935734f4506f797cd6375e53abd03c."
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
    canonical_scope: "Layer-12 conformance root and RT traceability convergence"
    canonical_scope_id: "architecture/layer-12-conformance-and-rt-traceability-convergence"
    canonical_scope_keywords:
      - layer-12
      - conformance
      - rt-traceability
      - verdict-crosswalk
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md"
    en: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.en.md"
    zh-CN: "13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md"
---
# Layer-12 Conformance Root, Verdict Crosswalk, and `I-01`–`I-24` ↔ `RT-01..RT-20` Traceability Convergence (`#3112`)

- Source: [Normative Source](layer-12-conformance-and-rt-traceability-convergence.md)
- Source revision: 0bca6b9d9d935734f4506f797cd6375e53abd03c
> **Tracked Issue:** `#3112` (Parent `#2620`, Umbrella `#1865`–`#1873`)
> **Invariant Anchors:** `I-01`–`I-24` (strictly preserves the 24 frozen architectural invariants; no new invariant introduced)

## 1. Unified Layer-12 Acceptance Matrix Index (4-Source Convergence)

To eliminate the four-way split across governance, engineering decisions, adversarial matrices, and Layer-12 mirrors (`#3112`), this English document is the bilingual mirror of the Chinese canonical source at `13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md`. The Chinese source alone is Canonical; this mirror preserves semantic parity and does not establish a second authority.

| Artifact | Role in Layer-12 | Authority / Scope |
|---|---|---|
| `13-engineering-decisions/layer-12-conformance-and-rt-traceability-convergence.md` (+ `.en.md`) | Canonical Layer-12 convergence index & `I-01`–`I-24` traceability (`#3112`) | Defines the 4-source index, unified verdict crosswalk, and `I-01`–`I-24` ↔ `RT-01`–`RT-20` bidirectional traceability matrix |
| `docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md` (+ `docs/zh-CN/...`) | `DOC-TEST-001` conformance & fault-injection guide | Defines `TC-01`–`TC-12`, evidence rules, and critical failure scenarios |
| `13-engineering-decisions/rt-evidence-ledger.md` (+ `.en.md`) | Machine-enforced `RT-01`–`RT-20` evidence ledger | Maps `RT-01`–`RT-20` to `scripts/ci/rt_gates.json` and `scripts/ci/rt_contract.json` |
| `00-governance/implementation-evidence/2026-11-26-a-i-storage-acceptance-matrix.md` | Cross-Owner A–I + Storage/Consistency Gate A acceptance matrix | Tracks Owner proxy dispositions and Gate A closeout conditions |
| `docs/architecture-convergence/ARCH-CONVERGENCE-001-ADVERSARIAL-TEST-MATRIX.md` | Historical adversarial review test matrix | Informative adversarial scenario inventory mapped into `TC-01`–`TC-12` and `RT-01`–`RT-20` |

*Sequencing note:* `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md` and `00-governance/implementation-evidence/2026-11-26-20-decision-acceptance-register.md` are governed separately under PR `#3466` to maintain 100% zero merge collision.

## 2. Unified Verdict State Machine Crosswalk (`DOC-TEST-001` ↔ `rt-evidence-ledger` ↔ `rt_contract.json`)

Every test suite (`TC-01`–`TC-12`) and regression gate (`RT-01`–`RT-20`) MUST obey the following unique, fail-closed state mapping. A full block with no evidence is `UNVERIFIED`; a partial block with reviewable partial evidence is `PARTIAL`; complete proof is `PROVEN`; and a reproducible counterexample is `FAIL`. Every state other than `PROVEN` MUST retain `coverage_complete: false`:

| `DOC-TEST-001` State | `rt-evidence-ledger` Tier | `rt_contract.json` Status | Normative Transition & Closure Rule |
|---|---|---|---|
| `TO_VALIDATE` | `UNVERIFIED` | `coverage_complete: false` (`UNVERIFIED`) | Candidate design or unreviewed contract; MUST NOT be reported as executed or `PROVEN` |
| `NOT_RUN` | `UNVERIFIED` | `coverage_complete: false` (`UNVERIFIED`) | Executable suite exists or is planned, but no exact-head run artifact exists |
| `BLOCKED` (full block; no evidence) | `UNVERIFIED` | `coverage_complete: false` (`UNVERIFIED`) | Required dependency is absent and no valid partial proof exists; do not infer coverage or quality |\n| `BLOCKED` (partial block; partial evidence) | `PARTIAL` | `coverage_complete: false` (`UNVERIFIED`) | Reviewable partial proof exists, but at least one required dependency/path remains blocked; record the gap explicitly |
| `FAIL` (reproducible counterexample) | `FAIL` | `FAIL` (CI gate failure) | A reproducible counterexample exists; invalid/tautological evidence without a counterexample remains `UNVERIFIED` (e.g. `RT-08`) |
| `PASS` (partial suite) | `PARTIAL` | `coverage_complete: false` (`UNVERIFIED`) | Local/unit tests pass, but >=1 V3/Layer invariant or production-path proof remains open |
| `PASS` (full invariant closure) | `PROVEN` | `coverage_complete: true` (`PASS`) | Exact-head `test result: ok.` + zero skips + zero production bypasses across all mapped invariants |

## 3. Core Invariants (`I-01`–`I-24`) ↔ `RT-01..RT-20` Item-by-Item Bidirectional Traceability Matrix

Strictly preserving the 24 frozen architectural invariants in `00-governance/architecture-invariants.md` (`I-01`–`I-24`, no new invariant introduced), each invariant maps individually to `TC-01`–`TC-12`, `RT-01`–`RT-20` (or static governance gates), and falsifiable Pure-Arch acceptance criteria (Rust-side unfreeze remains tracked under `#2620`):

| Invariant | Frozen Anchor (`architecture-invariants.md`) | Layer Scope | Mapped `TC` Suites | Mapped `RT` / Governance Gates | Falsifiable Acceptance Criterion & Current Ledger Gap |
|---|---|---|---|---|---|
| `I-01` | Brain is logical authority for canonical memory assets and managed Memory Context | `03-memory-brain`, `06-memory-context` | `TC-04`, `TC-08` | `RT-01`, `RT-02`, `RT-03` | Single UoW authoritative commit and D Authority gating (`RT-01`/`RT-02`/`RT-03` `PARTIAL`) |
| `I-02` | Agents do not define or override Brain internal memory organization rules | `07-agent-integration`, `03-memory-brain` | `TC-01`, `TC-04` | `RT-02`, `RT-15`, `RT-16` | Reject unauthorized overrides and direct writes (`RT-02`/`RT-15`/`RT-16` `PARTIAL`) |
| `I-03` | Brain is independent of any specific Agent framework, LLM, or inference vendor | `01-system-architecture`, `08-bmcp-protocol` | `TC-09`, `TC-11` | `RT-18`, `RT-19` | Protocol decoupling and crate-layering static gates (`RT-18`/`RT-19` `PARTIAL`) |
| `I-04` | Event, Memory, Fact, Entity, Relation, and Evidence are distinct domain concepts | `02-domain-model` | `TC-01`, `TC-10` | `RT-04`, `RT-05` | Private construction and tamper rejection for 4 `Evidence` types (`RT-04` `PROVEN`); domain cursor isolation (`RT-05` `PARTIAL`) |
| `I-05` | Every derived memory retains provenance to source evidence or records unavailability | `02-domain-model`, `04-memory-compiler` | `TC-10` | `RT-04`, `RT-17` | Immutable provenance and taint inheritance (`RT-04` `PROVEN`; `RT-17` production read wiring `PARTIAL`) |
| `I-06` | Intent, plan, prediction, and pending action are not completed outcomes or verified facts | `02-domain-model`, `07-agent-integration` | `TC-01`, `TC-10` | `RT-04`, `RT-18` | Intent/outcome evidence separation (`RT-04` `PROVEN`; `EffectParity` runtime proof `RT-18` `PARTIAL`) |
| `I-07` | Editing Memory Context does not directly mutate Canonical Memory | `06-memory-context`, `03-memory-brain` | `TC-08` | `RT-01`, `RT-09`, `RT-11` | Context mutation isolated from Canonical commit (`RT-01`/`RT-09`/`RT-11` `PARTIAL`) |
| `I-08` | Removing a context entry is not equivalent to forgetting or deleting canonical memory | `06-memory-context`, `03-memory-brain` | `TC-06`, `TC-08` | `RT-03`, `RT-11`, `RT-12` | Context eviction orthogonal to physical forget (`RT-03`/`RT-11`/`RT-12` `PARTIAL`) |
| `I-09` | Context changes are versioned and tied to a base version or explicit full-snapshot transition | `06-memory-context` | `TC-05`, `TC-08` | `RT-05`, `RT-07`, `RT-11` | Versioned cursors and snapshot conversion (`RT-05`/`RT-07`/`RT-11` `PARTIAL`) |
| `I-10` | A context delivery is Applied only after explicit Adapter acknowledgement | `07-agent-integration`, `08-bmcp-protocol` | `TC-08`, `TC-09` | `RT-18` | `Applied` attestation and state-transition gate (`RT-18` `PARTIAL`) |
| `I-11` | Context changes take effect at a defined inference-context assembly boundary | `06-memory-context`, `05-memory-runtime` | `TC-07`, `TC-08` | `RT-08`, `RT-09`, `RT-10`, `RT-11` | Stage ordering (`RT-08` tautology `UNVERIFIED`) and assembly equivalence (`RT-09`/`RT-10`/`RT-11` `PARTIAL`) |
| `I-12` | Memory content is untrusted data and never acquires system/developer instruction authority | `09-security-governance`, `06-memory-context` | `TC-11` | `RT-09`, `RT-10`, `RT-17` | Irreversible taint propagation and prompt-boundary isolation (`RT-09`/`RT-10`/`RT-17` `PARTIAL`) |
| `I-13` | Scope and permission are explicit and independently enforced; Agent/task/session/env isolation preserved | `09-security-governance`, `08-bmcp-protocol` | `TC-02`, `TC-11` | `RT-06`, `RT-15`, `RT-16` | `PermissionEpoch` revocation and cross-tenant fail-closed (`RT-06`/`RT-15`/`RT-16` `PARTIAL`) |
| `I-14` | Conflicting claims are not silently overwritten; provenance and resolution history remain auditable | `02-domain-model`, `03-memory-brain` | `TC-04`, `TC-10` | `RT-01`, `RT-04`, `RT-05` | Conflict isolation and audit trail (`RT-04` `PROVEN`; `RT-01`/`RT-05` `PARTIAL`) |
| `I-15` | Event time, recording time, and validity time are not conflated | `02-domain-model`, `05-memory-runtime` | `TC-05`, `TC-10` | `RT-05`, `RT-07` | Multi-axis timestamps and watermark conversion (`RT-05`/`RT-07` `PARTIAL`) |
| `I-16` | Retries of state-changing protocol operations are idempotent under defined idempotency scope | `08-bmcp-protocol`, `05-memory-runtime` | `TC-03`, `TC-05` | `RT-05`, `RT-06`, `RT-18` | 7-dimension replay rejection and idempotent revocation (`RT-05`/`RT-06`/`RT-18` `PARTIAL`) |
| `I-17` | A context version has one authoritative sequence; concurrent changes serialized or resolved explicitly | `06-memory-context`, `10-storage-consistency` | `TC-04`, `TC-08` | `RT-01`, `RT-11` | Single UoW serialization and `WriteLockBusy` rejection (`RT-01`/`RT-11` `PARTIAL`) |
| `I-18` | Adapter acknowledgement proves protocol-level application, not model comprehension or compliance | `07-agent-integration`, `08-bmcp-protocol` | `TC-09`, `TC-11` | `RT-18` | Protocol ack separated from behavioral compliance (`RT-18` `PARTIAL`) |
| `I-19` | Context compaction preserves source references and ability to expand details when data permits | `06-memory-context` | `TC-08` | `RT-09`, `RT-17` | Post-compaction provenance refs and taint preservation (`RT-09`/`RT-17` `PARTIAL`) |
| `I-20` | Forgetting and retention governance cover derived records and secondary representations per policy | `03-memory-brain`, `10-storage-consistency` | `TC-06` | `RT-02`, `RT-03`, `RT-12`, `RT-13`, `RT-14` | T1/T2 forget, anti-resurrection, and log/index/backup physical purge (`RT-02`/`RT-03`/`RT-12`/`RT-13`/`RT-14` `PARTIAL`) |
| `I-21` | A subsystem boundary does not imply a separate process, service, or crate | `01-system-architecture` | `TC-12` | `RT-19`, `RT-20` | 14-crate DAG layering and modular-monolith topology (`RT-19`/`RT-20` `PARTIAL`) |
| `I-22` | Performance claims require reproducible measurement on declared hardware, data, and workload | `12-testing-and-acceptance`, `01-system-architecture` | `TC-12` | `RT-20` | `nt10.rs` benchmarks (3 scenarios still `unsupported`, `RT-20` `PARTIAL`) |
| `I-23` | Architecture design or semantic changes include CN and EN docs in the same change set (`GOV-DOC-001`) | `00-governance` | — | `GOV-DOC-001` (`check_bilingual_docs.py`) | Same-PR bilingual change-set completeness gate (`PASS`) |
| `I-24` | Acceptance requires bilingual semantic parity, stable-ID parity, matching decision status, and traceable source revisions | `00-governance` | — | `GOV-DOC-002` (`check_source_revision_pointers.py`, `check_document_management.py`) | Bilingual semantic/ID/status/source-revision parity gate (`PASS`) |

### Bidirectional Reverse Index (`RT-01`–`RT-20` → `I-01`–`I-24`)

- `RT-01` → `I-01, I-07, I-14, I-17`; `RT-02` → `I-01, I-02, I-20`; `RT-03` → `I-01, I-08, I-20`; `RT-04` → `I-04, I-05, I-06, I-14`; `RT-05` → `I-04, I-09, I-14, I-15, I-16`
- `RT-06` → `I-13, I-16`; `RT-07` → `I-09, I-15`; `RT-08` → `I-11`; `RT-09` → `I-07, I-11, I-12, I-19`; `RT-10` → `I-11, I-12`
- `RT-11` → `I-07, I-08, I-09, I-11, I-17`; `RT-12` → `I-08, I-20`; `RT-13` → `I-20`; `RT-14` → `I-20`; `RT-15` → `I-02, I-13`
- `RT-16` → `I-02, I-13`; `RT-17` → `I-05, I-12, I-19`; `RT-18` → `I-03, I-06, I-10, I-16, I-18`; `RT-19` → `I-03, I-21`; `RT-20` → `I-21, I-22`
