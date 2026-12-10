---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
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
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    source: "01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md"
---

- Source: [01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md](../../../01-system-architecture/attention-budget-and-metacognitive-abstention-contract.md)
- Source revision: 9de1bd7f1ddf34e8cff6eaee52efec05184fda2c

# Attention Budget Boundary Disambiguation & Metacognitive First-Class `Abstained` Result Contract (CM11-04)

## 1. Scope, Owners & Invariants
- **Scope**: Resolves `#3287` (`CM11-04`) by (a) disambiguating the `ATTENTION-COST-001` repository governance switching proxy from runtime LLM context attention degradation budgets, and (b) specifying the end-to-end metacognitive uncertainty and first-class `Abstained` result contract across `Observer -> Activation -> Context`.
- **Owners & Alignment**: Primary `Owner A` (System Architecture) with `Owner F` (Context) co-review; shares canonical `Abstained` semantics and rejection threshold fields with `CM11-06` (`COG-04` Abstention evaluation gate).
- **Invariants**: Enforces `I-07`, `I-16`, and `I-23`/`I-24`. Stage-2 back-edits to `01-system-architecture/ATTENTION-COST-001.{en,zh-CN}.md`, `data-flows.md`, `component-interactions.md`, and `system-quality-attributes.md` are deferred to avoid file collisions with in-flight PRs.

## 2. `ATTENTION-COST-001` Boundary & AC8 Consistency Contract
- **Strict Domain Separation**:
  - **Repository Governance Fan-Out Proxy**: Measures engineering work-item/file switching overhead in repository governance; it MUST NOT be cited as evidence of runtime LLM context-window quality.
  - **Runtime LLM Attention Degradation Budget**: Governs live prompt assembly with explicit bounds on effective context window, Lost-in-the-Middle positional decay threshold, and distractor token budget (grounded in Lost in the Middle, RULER, NoLiMa, and Chroma Context Rot).
- **AC8 Self-Consistency & Metadata Closure**:
  - Contradictory AC8 claims (e.g., declaring `AC8 SATISFIED` while also stating `does not prove AC8 is satisfied`) are FORBIDDEN; `ATTENTION-COST-001` MUST state a single scoped claim (`GOVERNANCE_PROXY_ONLY; RUNTIME_AC8_UNPROVEN`).
  - All section cross-references MUST resolve to valid headings and reciprocal `bilingual_counterpart` metadata MUST be populated across EN/zh-CN mirrors.

## 3. Metacognitive Propagation & First-Class `Abstained` Contract
- **Mandatory Propagation (`Observer -> Activation -> Context`)**: Uncertainty signals MUST NOT be silently dropped at stage boundaries. Every hop MUST carry:
  - `calibrated_confidence`: normalized `[0.0, 1.0]` calibrated score.
  - `evidence_sufficiency`: enum `SUFFICIENT | PARTIAL | INSUFFICIENT | CONFLICTING`.
  - `abstention_threshold`: active policy threshold synchronized with `COG-04`.
- **First-Class `Abstained` Outcome**: When `calibrated_confidence < abstention_threshold` or `evidence_sufficiency == INSUFFICIENT`, the pipeline MUST return first-class `Abstained { reason, missing_evidence_refs }` rather than fabricating a low-confidence synthesis (aligned with Self-RAG, Adaptive-RAG, and AbstentionBench):
  - `reason`: enum `LOW_CALIBRATED_CONFIDENCE | MISSING_REQUIRED_EVIDENCE | UNRESOLVED_CONFLICT | SCOPE_OR_FORGET_REDACTED`.
  - `missing_evidence_refs`: non-empty list of missing entity/claim/scope identifiers (sanitized under `I-13`/`I-20`).

## 4. Falsifiable Verification Gates (`GATE-CM11-04-01..04`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-CM11-04-01` | `ATTENTION-COST-001` consistency lint | `0` contradictory AC8 status claims, `0` broken section cross-references, `0` null `bilingual_counterpart`. |
| `GATE-CM11-04-02` | `COG-04` schema & enum parity | `data-flows` state machine and `COG-04` evaluation contract share identical `Abstained` enum and threshold fields. |
| `GATE-CM11-04-03` | `Observer -> Activation -> Context` trace audit | `0%` silent loss of `calibrated_confidence` or `evidence_sufficiency` across stage boundaries. |
| `GATE-CM11-04-04` | Bilingual parity (`I-23`/`I-24`) | `100%` structural, field-name, and gate-ID parity across `docs/en/` and `docs/zh-CN/`. |
