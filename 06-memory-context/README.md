---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: index
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "b96cc9e773280830217ee1c206988e21fbd4657a26a9dd95f20a267235b4fb34"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a normative root that carried no front-matter: records domain, role and the status the document states in its own body (Publication status: candidate architecture and historical review evidence). Claims no canonical authority (canonical_status stays Non-Canonical) and records no Owner approval. Pre-metadata content blob: 684490d1c4e2c3aeb0236a9083abf9a144f2744c."
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: null
    en: "docs/en/06-memory-context/README.md"
    zh-CN: "docs/zh-CN/06-memory-context/README.md"
---
# Session G — Memory Context package

**Publication status:** candidate architecture and historical review evidence; not a frozen cross-owner contract.

This package contains G's proposed Memory Context architecture, G-owned semantic decisions and delegated review records. It is published as a bounded design baseline for continued integration, not as evidence of production implementation or a global Applied/Forget acceptance.

## Authority and evidence boundary

- G owns desired Context membership, ordering, eligibility, budget, immutable Context versions, reconciliation and delivery intent.
- D owns Canonical Memory and ForgetFence; F owns retrieval/archive; I owns identity, permission and global governance; C owns the final request boundary and provider outcome; H owns transport/Adapter evidence; Storage owns durable serialization and recovery.
- No G document in this package overrides another Owner's authority or substitutes for that Owner's exact-version acceptance.
- Role-based/delegated G reviews and acceptance records were prepared centrally under the user's instruction. They are not independent human Owner signatures and must not be represented as such.
- Some review artifacts pin historical branch HEADs and Blob SHAs. Before relying on a decision for current integration, refresh the exact source branch and re-review the exact current artifact.
- The Phase 3.8.22 contract is a normative design draft only: implementation NOT VERIFIED; crash/restart/restore tests NOT RUN; C/G/H Applied freeze NO; production egress NOT AUTHORIZED.
- The earlier main-branch three-party review remains preserved as a historical FAIL snapshot. The follow-up review is stored separately and does not erase that history.

## Current package disposition

**CANDIDATE FOR CONTINUED CROSS-OWNER INTEGRATION — NOT FROZEN.** Generic Scope, cross-module wire details, global Forget completion, production Applied evidence, durable replay, Storage linearization and exact current Owner acceptances remain open.

## Implementation Mapping

Measured against `origin/main` at `16682c4f0acdd10f45f1b4fb4ca3ae1719597e35`. Rows record where a responsibility is written down and where an entry point exists in the tree; they do not assert conformance, Owner acceptance or any runtime result.

| Context responsibility | Written down at | Entry point present at | Status |
|---|---|---|---|
| Identity, tiers, entries, tombstones and snapshot validation | `06-memory-context/context-architecture.md:80` | `crates/memory-context/src/lib.rs:15`, `:63`, `:118`, `:141`, `:664` | PRESENT (source only) |
| Budget vector and independent usage dimensions | `06-memory-context/context-budget-and-sufficiency.md:12` | `crates/memory-context/src/budget.rs:21`, `:39` | PRESENT (source only) |
| Budgeted selection, coverage and drop reasons | `06-memory-context/context-budget-and-sufficiency.md:42` | `crates/memory-context/src/lib.rs:1332`, `:1220`, `:1237` | PRESENT (source only) |
| Context build and omission reporting | `06-memory-context/context-architecture.md:70` | `crates/memory-context/src/lib.rs:1582`, `:1779`, `:1543` | PRESENT (source only) |
| Sufficiency assessment and four-outcome reporting | `06-memory-context/context-budget-and-sufficiency.md:26` | `crates/memory-context/src/lib.rs:564`; `crates/memory-context/src/sufficiency_report.rs` | PRESENT (source only) |
| Change-set editing, versioning and commit planning | `06-memory-context/context-edit-operations.md:14` | `crates/memory-context/src/lib.rs:337`, `:856`, `:1941` | PRESENT (source only) |
| Delivery intent, attempt ledger and delivery lifecycle | `06-memory-context/context-manager.md` | `crates/memory-context/src/lib.rs:1789`; `src/delivery_ledger.rs:154`; `src/delivery_lifecycle.rs:116` | PRESENT (source only) |
| Forget currentness consumption | `06-memory-context/context-reconciliation.md` | `crates/memory-context/src/orthogonal/forget_currentness.rs:13`, `:30`, `:47` | PRESENT (source only) |
| Documented-to-code coverage record | `06-memory-context/context-implementation-coverage.md:1` | not applicable | DOCUMENTED (`decision_status: Draft`) |

The measured roll-up already lives in the entry architecture document at `06-memory-context/context-architecture.md:234`, `:270`, `:304` and `:329`, with mirrors at `docs/en/06-memory-context/context-architecture.md:229`, `:265`, `:299`, `:324` and `docs/zh-CN/06-memory-context/context-architecture.md:226`, `:262`, `:296`, `:321`. This index points at those tables and reproduces none of them.

## Deviation Register

`06-memory-context/context-architecture.md:270` records the measured classification 3 NONE / 6 PARTIAL / 0 DIVERGENT (`:281` total) for the reference behavior mapped above. The six PARTIAL classes are enumerated at `:283`:

| ID | Deviation class | Status | Basis |
|---|---|---|---|
| MG-DEV-01 | Environmental identity fail-closed enforcement | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-02 | Memory-content instruction and tool-authorization isolation | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-03 | Durable T2 delivery-attempt state | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-04 | Rust T3 adapter application and T4 recoverable saga | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-05 | Persistent T1 submission and restore reconciliation | PARTIAL | `06-memory-context/context-architecture.md:283` |
| MG-DEV-06 | Typed admission, producer registration and publication ordering | PARTIAL | `06-memory-context/context-architecture.md:283` |

PARTIAL means a symbol exists while the evidence boundary named in the same table remains unestablished; it is not a pass.

## Unimplemented Items

The measured roll-up at `06-memory-context/context-architecture.md:310` is `77-row map = 25 NOT IMPLEMENTED / 43 PARTIAL / 9 IMPLEMENTED`. Items that stay open at this index level:

| ID | Item | Status | Closure condition |
|---|---|---|---|
| MG-OPEN-01 | Requirement Graph, candidate optimizer, Compact, fidelity validator and overflow planner | NOT IMPLEMENTED (`context-architecture.md:310`) | A named implementation together with its tests |
| MG-OPEN-02 | Authoritative reconciliation and state recovery | NOT IMPLEMENTED (`context-architecture.md:304` table) | Recorded reconciliation-trigger evidence |
| MG-OPEN-03 | Typed cursor, producer admission and dependency registration | NOT IMPLEMENTED (`context-architecture.md:304` table) | Recorded admission-gate evidence |
| MG-OPEN-04 | Durable audit and machine-readable Applied record | NOT IMPLEMENTED (`context-architecture.md:304` table) | A durable record with recoverable evidence |
| MG-OPEN-05 | Exact current Owner acceptance for this package | NOT RECORDED (`06-memory-context/README.md:45`, `:59`) | An Owner acceptance naming the artifact version it covers |

## Responsibility and Ownership

Reproduced from `06-memory-context/context-architecture.md:329` (Owner Ruling 2026-12-01); ownership does not imply completed conformance.

| Area | Responsible Owner | Basis |
|---|---|---|
| Context implementation and context-specific reference behavior | CRATES/Context | `crates/memory-context/` |
| Runtime delivery, adapter application and Applied evidence | CRATES/Runtime | `crates/agent-integration/` |
| Storage and persistence implementation | CRATES/Storage | `crates/memory-store/` |
| Architecture-level cross-owner decisions and gates | Architecture Owner | Owner Ruling 2026-12-01 |
| Reference-model ownership and implementation-boundary accountability | CRATES/Context | `06-memory-context/reference-model/` |
| Entry-document governance and bilingual documentation gates | ARCH_DOC; META_GOV | `scripts/check_bilingual_docs.py` |

This index records presence and ownership only. It claims no conformance, no Owner acceptance and no runtime test.

## BMCP protocol-version lifecycle compatibility

Context consumers MUST preserve the BMCP protocol-version identity and follow [`08-bmcp-protocol/version-lifecycle-state-machine.md`](../08-bmcp-protocol/version-lifecycle-state-machine.md) plus [`version-release-policy.yaml`](../08-bmcp-protocol/version-release-policy.yaml). Historical audit and recovery retain the original protocol-version binding; BMCP lifecycle MUST NOT be conflated with ContextVersion. Runtime consumption is limited to the valid Phase 1 Baseline or a declared Canonical Current. All new requests for a `Deprecated` version MUST currently fail closed (be rejected): no approved `legacy_compat_grant` schema, independent validator, or runtime execution path exists. Only after the grant schema, validation rules, and runtime execution path are all formally approved and enabled may a new `Deprecated` request be admitted under authorization within a controlled compatibility window. This does not modify ContextVersion or ForgetFence. This is a documentation obligation, not evidence of implementation.
