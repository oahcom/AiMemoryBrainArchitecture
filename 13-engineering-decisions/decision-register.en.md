---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "M17 Engineering Decisions Owner"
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

# M17 Engineering Decision Register

## 1. Purpose and interpretation

This document consolidates decision identifiers and their recorded status.

It is an index, not a new decision authority.

The status of each record is taken from its existing source. Where a source
contains multiple levels of decision maturity, the distinction is retained
in the qualification column.

### Status vocabulary

| Status | Meaning |
|---|---|
| DECIDED | The responsible authority has recorded a decision. |
| RECOMMENDED | The source recommends a direction without establishing approval. |
| CANDIDATE | A proposed recommendation without completed approval. |
| BLOCKED | An explicit unresolved dependency prevents closure. |
| SUPERSEDED | An earlier recommendation has been explicitly replaced. |
| WITHDRAWN | The responsible authority explicitly withdrew the proposal. |
| OUT_OF_SCOPE | Not modified or adjudicated by this PR. |

A qualification such as `semantic principle decided; implementation open`
must not be shortened to a claim that the entire implementation is decided.

## 2. B-ADR-001 — Domain Model Decision Record

Source:

`domain-model-research/DOMAIN-REALITY-001-B/domain-model-decision-record.md`

Decision owner: B.

| ID | Status | Decision owner | Evidence anchor | This PR |
|---|---|---|---|---|
| B-DEC-001 | DECIDED (semantic principle); CANDIDATE (implementation ID algorithm) | B | Core entities Blob `8cb5a674eec8eac1f3c4d83c400dc08d00166f23` | INDEX_ONLY |
| B-DEC-002 | CANDIDATE | B | B Phase 3.6 typed identity Blob `0a6b78a842e550b58533b797cdfcd2d954ed6826`; I identity trust Blob `0cbf6bb7480db873790c454817593a9b1c5548ba` | INDEX_ONLY |
| B-DEC-003 | DECIDED | B | Lifecycle Blob `81c48c928cb5f9c76ca29d493fbd9479079e62f7`; epistemic/temporal Blob `8c03a20db1ed54c90db1d5c4c64f5ea7b1324ed7` | INDEX_ONLY |
| B-DEC-004 | BLOCKED | B | Overview Blob `4d1debc0ec19b3917f9e76d04bb66da4df4cd346`; bilingual guide Blobs `a9f53a453aec25c47c58c4aea75adc43c83028d3` and `8a19cebacf5aefb0aded5fdbfeaff406291a5cf1`; A PR #53 | INDEX_ONLY |
| B-DEC-005 | DECIDED (semantic distinctions); OPEN (identity granularity) | B | Core entities Blob `8cb5a674eec8eac1f3c4d83c400dc08d00166f23`; provenance Blob `e762f84c59f69de7a44baad2123aed46e1ffea16` | INDEX_ONLY |
| B-DEC-006 | CANDIDATE | B | Epistemic/temporal Blob `8c03a20db1ed54c90db1d5c4c64f5ea7b1324ed7` | INDEX_ONLY |
| B-DEC-007 | RECOMMENDED | B | Domain decision record, B-DEC-007; Martin Fowler Event Sourcing; Temporal Event History | INDEX_ONLY |
| B-DEC-008 | RECOMMENDED | B | Domain decision record, B-DEC-008; W3C RDF 1.1, OWL 2, PROV-O | INDEX_ONLY |
| B-DEC-009 | DECIDED (semantic distinctions); BLOCKED (exact Applied/JF-10 contract) | B | G Applied Blob `aa3afa73d8a76cc6f025839c52bfbff6a983046`; C Final Request Blob `fd2f47ba6c89bb270e9f2bec956873cb7ae3592b`; H capability Blob `74be8374a67da385a5f0f8e34c7aef2b38b72bcf`; Storage JF-10 Blob `94679897e84a6f58fd8b9467b5249e1a885cb0b0` | INDEX_ONLY |
| B-DEC-010 | DECIDED (semantic split); OPEN (global completion and physical proof) | B | D Forget Blob `1f0391bc49d007c44ec74165bd33d37412cc7990`; I Global Forget Blob `9100061fa986fb6676656169de3fcf9fc1c72664`; Storage JF-10 Blob `94679897e84a6f58fd8b9467b5249e1a885cb0b0` | INDEX_ONLY |
| B-DEC-011 | DECIDED (B delegated L1/L2 semantic boundary); BLOCKED (joint Storage acceptance, fresh A review and L4 evidence) | B | B review Blob `e2bc4c8dde9706bfbe443269b702f1b5aa6965f6`; E review Blob `19d708bc29b6115d7bccb7d320781f452ee28b78`; Storage v3.2.11 manifest Blob `54a4f0dab7ab24f1f6fb01f8cc5c7da292f02c57` | INDEX_ONLY |
| B-DEC-012 | CANDIDATE / RECOMMENDED (semantic boundary); BLOCKED (production crypto/trust/ingress) | B | C review Blob `8fd6052cabf58a78962cc2e776398b2a40604bcd`; H correction Blob `4ba7e1699215d02224f805a15484b1da2e40c03f`; I review Blob `b6d1ea45825a1c2090abfba42474814f02f073a3`; A blocking review Blob `e12cd7b5c79e2234178014243fd51f2e7d51272e` | INDEX_ONLY |

### 2.1 Qualifications

**B-DEC-001**

The semantic principle is decided in the source record.
The concrete implementation ID algorithm remains a candidate.

**B-DEC-002**

Typed reference distinctions are proposed for canonical adoption.
Existing delegated technical evidence does not establish new B Owner
acceptance.

**B-DEC-003**

The separation of epistemic status from lifecycle is decided in the source.

**B-DEC-004**

Fact/Claim identity remains blocked.

The current B-preferred Option A is a candidate, not an approved
architecture. Formal Architecture Governance approval remains absent.

**B-DEC-005**

The distinction between Source, Evidence and Provenance is decided.
The independent identity granularity of every Source/Provenance edge
remains open.

**B-DEC-006**

Temporal distinctions are retained as a recommendation.
The exact schema and its authority remain open.

**B-DEC-007**

The recommendation is not a formally approved universal Event Sourcing
architecture.

**B-DEC-008**

The recommendation is not approval of a graph database or ontology.

**B-DEC-009**

Semantic distinctions are decided in the source record.
The exact Applied/JF-10 contract remains blocked.

**B-DEC-010**

The semantic distinction between Forget, Forgotten, Deleted and Purged
is decided. Global completion and physical purge evidence remain open.

**B-DEC-011**

B's delegated technical approval contains explicit clarifications.
Storage v3.2.11 has not been jointly accepted or frozen. Fresh A review
and L4 evidence remain required.

**B-DEC-012**

The semantic boundary remains a candidate/recommended direction.
Production crypto, trust and ingress remain blocked.

## 3. B-ADR-FACT-CLAIM-001

Source:

`domain-model-research/DOMAIN-REALITY-001-B/fact-claim-identity-adr.md`

| ID | Status | Decision owner | Evidence anchor | This PR |
|---|---|---|---|---|
| B-ADR-FACT-CLAIM-001 | BLOCKED | B / Architecture Governance approval required | ADR sections 1–11; B Owner evidence in §11.1; bilingual domain guides; A PR #53 | INDEX_ONLY |

Recorded source status:

`DECISION REQUEST / CANDIDATE — NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN`.

Current recommendation:

Option A — separate Fact attestation object and Claim proposition thread.

Recommendation status:

`CANDIDATE / NOT APPROVED`.

Historical recommendation:

C2 / Option B — Fact as a qualified Claim.

Relationship:

`SUPERSEDED` as the current B-preferred candidate only.

This does not mean that the entire ADR is superseded.

No Fact/Claim schema freeze is authorized by this register.

## 4. C Agent Integration Decision Record

Source:

`technology-research/TECH-REALITY-001-C/agent-integration-decision-record.md`

Decision owner: C.

| ID | Status | Decision owner | Evidence anchor | This PR |
|---|---|---|---|---|
| C-DEC-001 | DECIDED | C | Agent integration decision record; current C overview and responsibility matrix | INDEX_ONLY |
| C-DEC-002 | DECIDED (boundary principle); OPEN (exact pipeline) | C | Agent integration decision record; B epistemic distinctions and C boundary | INDEX_ONLY |
| C-DEC-003 | CANDIDATE | C | Historical C Phase 3.8.4; five Provider Handoff outcomes | INDEX_ONLY |
| C-DEC-004 | CANDIDATE | C | Agent integration decision record; layered Provider Capability Registry proposal | INDEX_ONLY |
| C-DEC-005 | CANDIDATE | C | Agent integration decision record; A topology approval remains open | INDEX_ONLY |
| C-DEC-006 | CANDIDATE | C | Agent integration decision record; W3C Trace Context and I audit authority boundary | INDEX_ONLY |

### 4.2 Phase 1 Owner Rulings (2026-12-01)

The following five records index explicit Owner decisions with bounded scope. They do not enlarge the decisions beyond their stated scope and do not constitute evidence that implementation or validation has completed.

| ID | Status | Area | Decision, scope qualification and evidence anchor | Phase | Review condition | This PR |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | Retain all existing 13 physical Cargo crates without destructive consolidation. Map the four logical pillars to the 12 responsibility crates and list `crates/brain-cli` separately as the `E2E-VS-01` vertical-slice assembly entry. Logical pillars are documentation/architecture-vocabulary units; physical crates remain compilation and dependency units. Evidence: `ARCHITECTURE_ROADMAP.md`; `#1988`, `#2001`, `#2043`. | Phase 1 | Recheck that the Cargo workspace still contains the original 13 physical crates and that the roadmap mapping matches the workspace inventory; any topology change requires a separate ruling. | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` is the sole `DECIDED` protocol baseline for Phase 1. This decision governs Phase 1 protocol freeze and consistency; it does not adopt protocol capabilities beyond that version. Evidence: `#2062`, `#1999`, `#2022`. | Phase 1 | Recheck that protocol gates, baseline references and related documents point to BMCP `1.2.17`; changing the baseline requires a new explicit Owner decision. | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` features beyond `1.2.17` are classified as Phase 2 evolution items and MUST NOT block Phase 1 freeze or integration. This changes phase assignment only; it does not pre-approve the final design of any `1.3.0` feature. Evidence: `#2062`, `#1999`, `#2022`. | Phase 2 | Recheck that Phase 1 documents, gates and acceptance criteria do not make `1.3.0` features prerequisites; Phase 2 features require separate review and decision. | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Silent reinstatement is prohibited in Phase 1. Any restoration MUST be appended as a new Revision/Claim with new provenance, preserving append-only history. `ActorRef`, `ScopeRef` and monotonic `Epoch` in the already-merged `crates/memory-domain` and `crates/memory-authorization` are the authoritative strong-type baseline. External federation and key-rotation details are excluded from this scope. Evidence: `#2022`; `crates/memory-domain`; `crates/memory-authorization`. | Phase 1 | Recheck that reinstatement cannot reactivate or rewrite the revoked Revision/Claim and that the stated strong types are used for identity, Scope and Epoch; federation and key rotation are reviewed separately as Phase 2 work. | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | C / Storage | D is the sole logical Fence/Cursor issuer; local SQLite auto-increment sequences MUST NOT create a competing issuance authority. FTS5 remains `TO_VALIDATE` and may enter concurrent testing only as an external content index. It is promoted automatically to `DECIDED` only after `SC-04..18`, `TAB-G1..G5`, and Forget-erasure consistency are all green. Evidence: `#2022`; `crates/memory-event-store-sqlite`. | Phase 1 | Recheck that all Fence/Cursor values originate from D's authoritative issuance path and that no local SQLite sequence forks that authority; FTS5 promotion requires complete green evidence for `SC-04..18`, `TAB-G1..G5`, and Forget-erasure consistency. | `INDEX_ONLY` |

### 4.2 Phase 1 Owner Rulings (2026-12-01)

The following five records index explicit Owner decisions with bounded scope. They do not enlarge the decisions beyond their stated scope and do not constitute evidence that implementation or validation has completed.

| ID | Status | Area | Decision, scope qualification and evidence anchor | Phase | Review condition | This PR |
|---|---|---|---|---|---|---|
| C-DEC-007 | `DECIDED` | C / Architecture | Retain all existing 13 physical Cargo crates without destructive consolidation. Map the four logical pillars to the 12 responsibility crates and list `crates/brain-cli` separately as the `E2E-VS-01` vertical-slice assembly entry. Logical pillars are documentation/architecture-vocabulary units; physical crates remain compilation and dependency units. Evidence: `ARCHITECTURE_ROADMAP.md`; `#1988`, `#2001`, `#2043`. | Phase 1 | Recheck that the Cargo workspace still contains the original 13 physical crates and that the roadmap mapping matches the workspace inventory; any topology change requires a separate ruling. | `INDEX_ONLY` |
| C-DEC-008 | `DECIDED` | C / Protocol | BMCP `1.2.17` is the sole `DECIDED` protocol baseline for Phase 1. This decision governs Phase 1 protocol freeze and consistency; it does not adopt protocol capabilities beyond that version. Evidence: `#2062`, `#1999`, `#2022`. | Phase 1 | Recheck that protocol gates, baseline references and related documents point to BMCP `1.2.17`; changing the baseline requires a new explicit Owner decision. | `INDEX_ONLY` |
| C-DEC-009 | `DECIDED` | C / Protocol | BMCP `1.3.0` features beyond `1.2.17` are classified as Phase 2 evolution items and MUST NOT block Phase 1 freeze or integration. This changes phase assignment only; it does not pre-approve the final design of any `1.3.0` feature. Evidence: `#2062`, `#1999`, `#2022`. | Phase 2 | Recheck that Phase 1 documents, gates and acceptance criteria do not make `1.3.0` features prerequisites; Phase 2 features require separate review and decision. | `INDEX_ONLY` |
| C-DEC-010 | `DECIDED` | C / Security & Identity | Silent reinstatement is prohibited in Phase 1. Any restoration MUST be appended as a new Revision/Claim with new provenance, preserving append-only history. `ActorRef`, `ScopeRef` and monotonic `Epoch` in the already-merged `crates/memory-domain` and `crates/memory-authorization` are the authoritative strong-type baseline. External federation and key-rotation details are excluded from this scope. Evidence: `#2022`; `crates/memory-domain`; `crates/memory-authorization`. | Phase 1 | Recheck that reinstatement cannot reactivate or rewrite the revoked Revision/Claim and that the stated strong types are used for identity, Scope and Epoch; federation and key rotation are reviewed separately as Phase 2 work. | `INDEX_ONLY` |
| C-DEC-011 | `DECIDED` | C / Storage | D is the sole logical Fence/Cursor issuer; local SQLite auto-increment sequences MUST NOT create a competing issuance authority. FTS5 remains `TO_VALIDATE` and may enter concurrent testing only as an external content index. It is promoted automatically to `DECIDED` only after `SC-04..18`, `TAB-G1..G5`, and Forget-erasure consistency are all green. Evidence: `#2022`; `crates/memory-event-store-sqlite`. | Phase 1 | Recheck that all Fence/Cursor values originate from D's authoritative issuance path and that no local SQLite sequence forks that authority; FTS5 promotion requires complete green evidence for `SC-04..18`, `TAB-G1..G5`, and Forget-erasure consistency. | `INDEX_ONLY` |

### 4.1 Qualifications

C-DEC-001 records the boundary principle that Agent Runtime remains
outside Brain's canonical domain authority.

C-DEC-002 records that model output is untrusted candidate data.
The exact pipeline remains open.

C-DEC-003 retains a five-state Provider Handoff candidate:
HANDOFF_ACCEPTED, HANDOFF_REJECTED, NOT_INVOKED, UNKNOWN and IN_DOUBT.
Exact joint adoption remains open.

C-DEC-004 proposes a layered Provider Capability Registry.
It is not an approved implementation contract.

C-DEC-005 proposes a modular integration layer in a local-first modular
monolith. A topology approval remains absent.

C-DEC-006 proposes W3C trace context for causal observability.
It does not transfer audit or authorization authority from I.

The following remain open in the source record:

- C crypto profile and I trust profile registration.
- H 1.2.15 validator/CI and Storage successor bundle.
- G Applied exact predicate and end-to-end acceptance.
- I tool permission/capability policy.
- Provider API version and SDK/license pins.
- Runtime repository and accountable engineering owner.

## 5. ADR-RUN-001 through ADR-RUN-004

These records belong to:

`14-ai-development/adr/`

They are included for cross-partition decision reconciliation only.

They are not modified by this PR.

| ID | Status | Decision owner | Evidence anchor | This PR |
|---|---|---|---|---|
| ADR-RUN-001 | CANDIDATE (PROPOSED; decision pending) | A; I/security; pilot Owner | `14-ai-development/adr/ADR-RUN-001-durable-store-and-transaction-boundaries.md` | OUT_OF_SCOPE |
| ADR-RUN-002 | CANDIDATE (PROPOSED; decision pending) | A; I/security/governance; pilot Owner | `14-ai-development/adr/ADR-RUN-002-github-app-webhook-security-and-secrets.md` | OUT_OF_SCOPE |
| ADR-RUN-003 | CANDIDATE (PROPOSED; decision pending) | A; I/security/governance; pilot Owner; Testing/Quality | `14-ai-development/adr/ADR-RUN-003-owner-worker-isolation-and-execution-boundary.md` | OUT_OF_SCOPE |
| ADR-RUN-004 | CANDIDATE (DRAFT; no independent Owner approval recorded) | No independent Owner approval recorded; delegated operator recorded the draft | `14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.md`; `ADR-RUN-004-typed-engineering-memory.en.md` | OUT_OF_SCOPE |

### 5.1 Original status preservation

ADR-RUN-001:

`PROPOSED — decision pending Owner, I/security and independent review`.

ADR-RUN-002:

`PROPOSED — decision pending`.

ADR-RUN-003:

`PROPOSED — decision pending`.

ADR-RUN-004:

`DRAFT — no independent Owner approval recorded`.

The register's `CANDIDATE` classification for these four entries is
a normalized index classification, not a change to their original
approval status.

ADR-RUN-004 retains its existing Draft metadata and Candidate
canonical status.

No RUN decision is approved by this register.

## 6. Register change semantics

The following values are used in the `This PR` column:

- `INDEX_ONLY`: status and evidence are indexed; underlying decision
  remains unchanged.
- `OUT_OF_SCOPE`: the record is referenced but not modified.

This PR does not:

- Close any blocked decision.
- Promote any candidate.
- Revoke any existing decision.
- Create any new normative architecture requirement.
- Change any cross-owner approval boundary.

## 7. Register maintenance

Future changes to this register must:

1. Reference the exact source document.
2. Preserve the source decision identifier.
3. Preserve the source owner's authority.
4. Preserve candidate and blocked qualifications.
5. Record supersession at the narrowest applicable scope.
6. Never interpret a research-package merge as decision approval.
7. Never infer an owner decision from silence or implementation activity.
