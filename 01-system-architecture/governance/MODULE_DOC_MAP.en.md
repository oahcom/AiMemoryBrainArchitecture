---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "reference"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# Logical Module to Documentation Navigation (Non-normative Reference)

- Document ID: ARCH-MODULE-DOC-MAP-001
- Version: 1.1
- Status: Draft — Non-normative Reference (legacy 14-row carrier table retained solely for `check_module_doc_map.py` CI transition compatibility)
- English counterpart of: MODULE_DOC_MAP.md

## 1. Purpose and Authority Boundary

This document is an informative navigation reference between logical architecture domains and specification paths. It is not a code-module registry, implementation-mapping specification, or CI consistency contract.

This document and its mappings are **Non-normative Reference**: they do not establish, approve, or define an architecture-level one-to-one requirement between documentation paths and Rust crates, Cargo packages, or physical code units. “Non-normative” describes architecture authority only; it does not mean that the repository currently has no operational gate. The mechanical validation and merge-blocking effect currently applied by CI to the carrier table are a separate repository-process constraint, as described in the “Current CI transition limitation” below.

**Current CI transition limitation:** The existing `scripts/ci/check_module_doc_map.py` hard gate still mechanically validates the carrier table against the workspace: it checks crate/document-root pairing, uniqueness, and row-count equality. Consequently, a crate-topology change or a changed table row can currently fail CI even though this document grants the table no architecture authority. This is a temporary repository-process constraint, not a normative architecture requirement or evidence that crate layout defines architecture. Until the checker is changed outside this documentation-only scope, maintainers must treat such failures as an operational migration blocker—not as grounds to amend or reinterpret an approved architecture contract. Exit condition: the hard gate no longer requires crate/document-root bijection or row-count equality; its replacement validation must pass when crate topology changes without any normative-specification change.

## 2. Logical Domain Navigation

| Logical domain | Specification navigation path | Navigation scope |
|---|---|---|
| System architecture | `01-system-architecture/` | Mission, boundaries, logical components, responsibilities |
| Domain model | `02-domain-model/` | Domain concepts, identity, relationships, provenance |
| Memory Brain | `03-memory-brain/` | Canonical memory concepts and lifecycle |
| Memory compiler | `04-memory-compiler/` | Ingestion, extraction, normalization, consolidation |
| Memory runtime | `05-memory-runtime/` | Retrieval, activation, working-context planning |
| Memory context | `06-memory-context/` | Context model, versioning, synchronization |
| Agent integration | `07-agent-integration/` | Adapter and context-application boundaries |
| BMCP protocol | `08-bmcp-protocol/` | Protocol contracts and interoperability |
| Security governance | `09-security-governance/` | Security, identity, authorization, Forget governance |
| Storage consistency | `10-storage-consistency/` | Persistence, transaction semantics, recovery, consistency |
| Engineering decisions | `13-engineering-decisions/` | Formal decisions and technical rulings |

These paths locate the relevant domain specifications. They do not define physical deployment units, crate ownership, code dependencies, or build/compilation order.

### 2.1 Documentation Root and Carrier Crate Navigation (Non-normative Reference)

The table below only records the factual navigation fact "which crate currently happens to host the code nearest to a given documentation root". It is not a normative one-to-one architecture contract, not a code-module registry, and it constrains no architecture specification, crate count, or dependency graph. **Operational caveat:** the current CI hard gate nevertheless enforces a temporary one-to-one inventory check, as disclosed in §1; that enforcement is not architecture authority and remains an unresolved migration limitation. `crates/**` has zero authority over architecture specifications.

| # | Documentation root | Carrier crate | Navigation note |
|---:|---|---|---|
| 1 | `00-governance` | `memory-authorization` | Governance and authorization conventions |
| 2 | `01-system-architecture` | `bmcp-server` | System architecture and service boundary |
| 3 | `02-domain-model` | `memory-domain` | Domain model and concept conventions |
| 4 | `03-memory-brain` | `memory-store` | Memory Brain core concepts |
| 5 | `04-memory-compiler` | `memory-compiler` | Compilation pipeline and conventions |
| 6 | `05-memory-runtime` | `memory-runtime` | Runtime behavior and constraints |
| 7 | `06-memory-context` | `memory-context` | Context model and delivery constraints |
| 8 | `07-agent-integration` | `agent-integration` | Agent integration boundary |
| 9 | `08-bmcp-protocol` | `bmcp-protocol` | Protocol structure and conventions |
| 10 | `09-security-governance` | `memory-storage` | Security governance and storage access constraints |
| 11 | `10-storage-consistency` | `memory-storage-sqlite` | Physical storage consistency |
| 12 | `docs/zh-CN/12-testing-and-acceptance` | `brain-cli` | Testing and acceptance specification |
| 13 | `13-engineering-decisions` | `memory-event-store` | Engineering decisions and technical rulings |
| 14 | `14-ai-development` | `memory-event-store-sqlite` | AI development governance and execution constraints |

**Known Distorted Mapping Disclosure (`#3141`):** Rows 1 (`00-governance -> memory-authorization`), 10 (`09-security-governance -> memory-storage`), 13 (`13-engineering-decisions -> memory-event-store`), and 14 (`14-ai-development -> memory-event-store-sqlite`) are artificial placeholders forced by the legacy 1:1 bijection checker and carry **zero architectural or ownership meaning**. This transitional table will be retired once a separate CI lane removes the bijection requirement in `scripts/ci/check_module_doc_map.py`.

The table's contents and row count do not define, amend, or adjudicate architecture requirements. However, until the current checker removes the corresponding checks, a table change or crate-topology change may still trigger a CI merge-gate failure. Such a failure is an operational repository-process constraint; it does not make the table an architecture specification or grant it architecture decision authority. Any change to architecture requirements must be made in the owning normative specification, never by editing this table.

## 3. Bilingual Documentation Navigation

`docs/en/<domain>/` and `docs/zh-CN/<domain>/` may contain reader-facing language counterparts. Their existence, directory layout, or count does not establish implementation ownership or physical package mapping.

## 4. Implementation and Reference-Model Boundary

- `crates/**` is outside the normative architecture authority layer and has zero authority to define, amend, or veto architecture requirements.
- Rust crate count, Cargo package boundaries, dependency graphs, and compilation/build order are implementation details, not architecture constraints.
- Issue #1874 may retain its non-normative reference-model and staged reference-validation evidence-tracking responsibilities. Neither that issue nor its reference implementation can reverse-constrain or invalidate approved architecture specifications.
- Any conflict must be resolved against the applicable approved pure-architecture contract, not by adapting the contract to an implementation.

## 5. Change Rules

Update this navigation reference when logical domain paths change. Such an update does not authorize changes to code packages, crate counts, implementation dependencies, or CI enforcement. Any architecture requirement change must be made in its owning normative specification and follow the applicable approval process.
