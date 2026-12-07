# Memory IR and Memory Compiler Architecture Breakthrough Research

- Research ID: MB-IR-001
- Revision: M21 Round 1
- Status: CANDIDATE / TO_VALIDATE
- Audit baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Governing architecture: V3 architecture freeze

## 1. Executive Summary

This research evaluates whether a lightweight, typed and versioned Memory Intermediate Representation (Memory IR) can reduce duplicated transformations inside the existing Compiler.

The recommendation remains conditional:

**Evaluate Shadow IR before introducing any additional production representation.**

Memory IR must not:

- Become a second canonical schema.
- Own canonical identity or lifecycle.
- Establish Forget or Permission authority.
- Replace the existing Compiler pipeline.
- Introduce independent persistence or transaction ownership.
- Bypass the approved canonical commit and publication boundaries.

## 2. Frozen Baseline and Domain Decisions

### 2.1 Compiler Authority

The V3 contract establishes the following relevant boundaries:

- `memory-domain` owns canonical domain value objects.
- `memory-compiler` is an application-layer component.
- Compiler coordination uses the approved domain and storage Ports.
- SQLite-specific persistence belongs outside the Compiler.
- `memory-event-store-sqlite` is the sole physical adapter for the event-store Ports.
- Canonical commit and D Fence authority must not be duplicated inside IR.

The Compiler must preserve the approved dependency and transaction architecture.

### 2.2 Fact and Claim

The historical report treated the Fact/Claim relationship as ADR-BLOCKED.

OWNER-DECISION-FACT-CLAIM-001 supersedes only the earlier statement that no semantic option had been selected: it selects Option A (separate Fact attestation and Claim proposition), with FactRevision -> ClaimRevision 1:N as the semantic relationship; B-ADR-FACT-CLAIM-001 remains ADR-BLOCKED for canonical schema freeze and downstream implementation mapping until its own §8 conditions are satisfied, and no consumer may treat this semantic selection as schema-freeze authority.

The frozen relationship is:

`FactRevision -> ClaimRevision 1:N`

Memory IR must preserve this relationship when representing revision-level candidates and commit projections.

It must not reinterpret Fact and Claim as interchangeable objects or invent a competing relationship.

### 2.3 Phase Boundaries

Memory IR is a research proposal, not an authorization to introduce Phase 2 functionality into Phase 1.

Any implementation must follow the applicable V3 phase and acceptance boundaries.

## 3. Proposed IR Boundaries

A narrow IR may contain four conceptual layers.

| Layer | Responsibility | Authority |
|---|---|---|
| L0 Source Envelope | Immutable source references and input metadata | Non-authoritative |
| L1 Extraction IR | Extracted mentions and assertion candidates | Non-authoritative |
| L2 Semantic IR | Validated candidate relationships, temporal and Scope qualifications | Non-authoritative |
| L3 Commit Projection | Mapping into the approved canonical commit contract | D remains authoritative |

### 3.1 L0 — Source Envelope

Potential contents:

- Source identity.
- Source version.
- Source digest.
- Source locator.
- Acceptance metadata.
- Applicable Scope references.

The envelope must not assert canonical truth merely because a source was accepted.

### 3.2 L1 — Extraction IR

Potential contents:

- Entity mentions.
- Assertion candidates.
- Event candidates.
- Evidence spans.
- Extraction diagnostics.

Model-generated output remains a proposal.

### 3.3 L2 — Semantic IR

Potential contents:

- Typed candidate relationships.
- Temporal qualifications.
- Scope qualifications.
- Evidence links.
- Provenance edges.
- Conflict sets.
- Validation findings.

Semantic validation must not independently authorize publication.

### 3.4 L3 — Commit Projection

L3 maps validated candidate data to the current canonical contract.

It does not:

- Mint canonical IDs independently.
- Establish lifecycle transitions.
- Establish authorization.
- Advance D Fence.
- Commit directly to SQLite.
- Publish before the required authority checks.

## 4. Compiler Passes and Provenance

A potential narrow pipeline is:

1. Parse and normalize source input.
2. Extract candidate information.
3. Validate structure and types.
4. Validate Scope and applicable temporal constraints.
5. Attach Evidence and Provenance.
6. Preserve and propose conflicts.
7. Generate a D-contract-specific commit projection.
8. Submit through the existing canonical commit boundary.
9. Publish only after the applicable dependency and authority gates.

### 4.1 Provenance Requirements

A candidate IR should preserve provenance. The first adoption question is:


1. Does IR reduce transformation complexity? **Not proven.** It may reduce repeated interpretation but adds stages and version-governance cost.

The provenance record should include:

- Exact source version and digest.
- Source locator or span.
- Parent candidate references.
- Transformation identity and version.
- Input and output digests.
- Model and prompt metadata where applicable.
- Relevant schema and policy versions.
- Explicit unavailable or redacted-source reasons.

A free-form provenance string is insufficient when structured lineage is required.

### 4.2 Reproducibility Classes

| Class | Meaning |
|---|---|
| R0 | Pure deterministic transformation |
| R1 | Repeatable with pinned external dependency snapshots |
| R2 | Reuses recorded model output for deterministic downstream processing |
| R3 | Performs a new model invocation and therefore represents a new attempt |

A replay must never imply that an old authorization or Forget receipt is still valid.

## 5. Validation, Migration and Risks

### 5.1 Required Comparison

Before adopting IR, compare it with the existing Compiler using identical source inputs.

Measure:

- Candidate output equivalence.
- Provenance completeness.
- Number of duplicated transformations.
- Schema and adapter count.
- Deterministic replay.
- Incremental invalidation precision.
- Memory and CPU overhead.
- Failure and recovery behavior.

### 5.2 Migration Sequence

1. Preserve the existing production path.
2. Select one representative source type.
3. Produce Shadow IR without changing canonical writes.
4. Compare outputs and diagnostics.
5. Review the design with affected Owners.
6. Consider a narrow migration only after measured benefit and approval.
7. Preserve a rollback path.

### 5.3 Risks

- Duplicate representation and conversion.
- Version compatibility overhead.
- Incomplete provenance.
- Incorrect incremental invalidation.
- Stale governance evidence.
- Accidental expansion of Compiler authority.
- Historical schema migration complexity.

## 6. Open Questions

**OQ-01 — Existing Capability**

Do the detailed current Compiler contracts already provide the proposed typed representation and provenance capabilities?

**OQ-02 — Incremental Correctness**

How can incremental recompilation invalidate exactly the affected derivation graph without reusing stale Permission or Forget evidence?

**OQ-03 — Adoption Threshold**

What measured reduction in transformation complexity would justify introducing and maintaining a separate IR versioning contract?

## 7. Final Disposition

| Decision | Status |
|---|---|
| V3 domain and transaction authority | DECIDED |
| FactRevision to ClaimRevision relationship | DECIDED |
| Memory IR as an internal candidate | CANDIDATE |
| Shadow evaluation | RECOMMENDED |
| Production adoption | NOT APPROVED |
| Replacement of canonical domain objects | REJECTED |
| Independent IR persistence authority | REJECTED |

**Conclusion: Memory IR may be useful as a narrow internal Compiler contract, but its value must be demonstrated against existing capabilities before production adoption.**
