---
document_metadata:
  domain: architecture
  role: index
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

# M17 — Engineering Decisions

## 1. Purpose

This directory contains engineering decision records, architecture research,
technology evaluations, and decision-status reconciliation.

It is the engineering-decision documentation partition.

It does not independently establish system-wide normative requirements,
override domain-owner authority, approve implementation, or freeze technology.

Authoritative requirements remain in their respective specification
partitions. Engineering decisions must reference those requirements
rather than silently replace them.

## 2. Authority boundary

1. A document marked `Non-Canonical` cannot independently establish
   a canonical domain contract.
2. A document marked `Informative` provides engineering context and
   recommendations, not mandatory normative requirements.
3. A `CANDIDATE` recommendation is not an approved decision.
4. A `BLOCKED` decision cannot be consumed as a completed decision.
5. Merging a research package into main does not establish its
   recommendations as accepted architecture.
6. Decisions owned by another domain remain subject to that domain
   owner's authority.
7. Historical baselines and superseded recommendations remain available
   as evidence but must not be mistaken for current decisions.
8. This partition does not grant Architecture Governance approval by
   documenting, indexing, or reconciling an existing proposal.

## 3. Document classification

| Document | Classification | Authority |
|---|---|---|
| `technology-architecture-blueprint.md` | Candidate system-wide blueprint | Non-Canonical / Informative |
| `domain-model-research/DOMAIN-REALITY-001-B/` | Domain research and candidate decision records | Research; no canonical freeze |
| `technology-research/TECH-REALITY-001-A/` | Independent technology research | Research; no approved technology selection |
| `technology-research/TECH-REALITY-001-C/` | Agent integration research | Research; no technology freeze |
| `decision-register.md` | Decision-status index | Non-Canonical / Informative |

No research directory is promoted to canonical status by this index.

## 4. Research package index

### 4.1 Domain model research — DOMAIN-REALITY-001-B

Location:

`domain-model-research/DOMAIN-REALITY-001-B/`

Owner: B.

Purpose:
- Domain identity and entity boundaries.
- Fact and Claim semantics.
- Lifecycle and epistemic status.
- Temporal semantics.
- Provenance and evidence.
- Cross-owner domain reconciliation.

Current status:

`IN_PROGRESS — B0 PARTIAL / NOT PASSED; no canonical freeze`.

Important decision records:

- `domain-model-decision-record.md`
  - B-ADR-001.
  - Contains B-DEC-001 through B-DEC-012.
  - Records recommendations and existing semantic distinctions.
  - Does not blanket-approve every recommendation.

- `fact-claim-identity-adr.md`
  - B-ADR-FACT-CLAIM-001.
  - DECISION REQUEST / CANDIDATE.
  - NOT DECIDED, NOT ACCEPTED, NOT SCHEMA-FROZEN.
  - The current B-preferred Option A remains a candidate.
  - Formal Architecture Governance approval is absent.

The earlier C2/Option B recommendation is superseded as the current
B-preferred candidate. Its historical record is retained.

### 4.2 Technology research — TECH-REALITY-001-A

Location:

`technology-research/TECH-REALITY-001-A/`

Owner: A.

Purpose:
- Technology feasibility.
- Architecture complexity.
- Existing implementation baseline.
- Storage, retrieval, inference and deployment evaluation.

Current status:

`PARTIAL — RESEARCH DOCUMENTS IN PROGRESS; INDEPENDENT REVIEW NOT STARTED`.

The three technology stacks remain candidates.

No technology selection or production-readiness approval is implied.

The baseline directory contains historical evidence. Its baseline commit
must not be mistaken for the current main revision.

### 4.3 Agent integration research — TECH-REALITY-001-C

Location:

`technology-research/TECH-REALITY-001-C/`

Owner: C.

Purpose:
- Agent and Brain responsibility boundaries.
- Provider integration.
- Untrusted model output.
- Handoff outcome semantics.
- Capability registration.
- Execution and telemetry boundaries.

Current status:

`RESEARCH IN PROGRESS; NOT FROZEN; INDEPENDENT REVIEW PENDING`.

The decision record contains C-DEC-001 through C-DEC-006.

C-DEC-001 and C-DEC-002 record decided boundary principles.
C-DEC-003 through C-DEC-006 remain candidates.

The existence of those two decided principles does not approve the
remaining integration architecture.

## 5. TAB-001 disposition

`technology-architecture-blueprint.md` remains:

- Document ID: TAB-001.
- Approval: Draft.
- Evidence verification: Unverified.
- Canonical status: Non-Canonical.
- Normative status: Informative.

TAB-001 is retained as a system-wide engineering blueprint.

It is not superseded as a document, but it does not supersede
domain-owned contracts or research decision records.

Its candidate recommendations must be reconciled against the current
decision register before implementation decisions are inferred.

TAB-001 freeze gates are not evidence that those gates have passed.

## 6. Decision register

`decision-register.md` is the consolidated navigation point for:

- B-ADR-001 and B-DEC-001 through B-DEC-012.
- B-ADR-FACT-CLAIM-001.
- C-DEC-001 through C-DEC-006.
- ADR-RUN-001 through ADR-RUN-004.

The register records source status, decision ownership, evidence anchors,
and partition scope.

It does not change the status of any underlying decision.

## 7. Cross-partition ADR boundary

The following records are indexed for reconciliation only:

- `14-ai-development/adr/ADR-RUN-001-durable-store-and-transaction-boundaries.md`
- `14-ai-development/adr/ADR-RUN-002-github-app-webhook-security-and-secrets.md`
- `14-ai-development/adr/ADR-RUN-003-owner-worker-isolation-and-execution-boundary.md`
- `14-ai-development/adr/ADR-RUN-004-typed-engineering-memory.md`

These records remain owned by their existing decision authorities.

M17 does not modify, approve, supersede, or assume ownership of them.

## 8. Supersession and historical-document rules

Supersession is scoped to an explicit decision, recommendation, or document.

A newer recommendation does not automatically supersede an entire research
package.

A historical baseline does not become invalid merely because a newer
baseline exists.

The following distinctions must be maintained:

- `SUPERSEDED`: a specific earlier recommendation or record has been
  explicitly replaced.
- `DUPLICATE`: two records represent the same material and one is
  designated as the retained reference.
- `CANDIDATE`: proposed but not approved.
- `BLOCKED`: a decision is prevented from closure by an explicit blocker.
- `WITHDRAWN`: its owner explicitly withdrew the proposal.
- `OUT_OF_SCOPE`: the current change does not modify the record.
- `DECIDED`: the responsible authority has recorded the decision.

No document is classified as `DUPLICATE` or `SUPERSEDED` merely because
it contains overlapping information.

## 9. Change boundary

This partition may consolidate navigation, decision status, historical
relationships, and engineering-decision documentation.

It does not:

- Rewrite normative specifications in partitions 01–10.
- Change domain ownership.
- Approve unresolved decisions.
- Freeze a schema or technology.
- Change ADRs under `14-ai-development/adr/`.
- Authorize implementation or production deployment.

## 10. Current conclusion

M17 is a documentation and decision-reconciliation partition.

The three research packages remain distinct research artifacts.

TAB-001 remains an informative candidate blueprint.

The consolidated decision register is the navigation authority for
decision status, not a replacement for the original decision authorities.

No architecture-wide canonical freeze is asserted by this partition.

## 11. Historical REQ Audit & Calibration Ledger Index (`#2699`)

- [`req-2699-historical-audit-and-calibration-ledger.md`](req-2699-historical-audit-and-calibration-ledger.md) (English mirror: [`req-2699-historical-audit-and-calibration-ledger.en.md`](req-2699-historical-audit-and-calibration-ledger.en.md)): Records the pure-architecture audit ledger for the 12 historical top-level REQs (`#262`–`#266`, `#345`–`#351`) and the 5-tier inventory of 118 `[待实测校准]` placeholders (zero edits to forbidden code/benchmark paths; awaiting Owner triage and `#2690`/`#2184` empirical calibration).
