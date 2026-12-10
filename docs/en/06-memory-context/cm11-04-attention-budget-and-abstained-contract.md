---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version:
        scheme: content-hash
        value: "b9e30e7c54b0ebd10c4c0f355c4cae17d382e534faed9e75fe52e69c6489da96"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-520/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Language mirror pinned to root blob 60f58ab86880c2cc96b2557cab2ca652ee33bd7f; created for Issue #3287 under AID-2027-520."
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
    canonical_scope: "CM11-04 Attention-Degradation Budget and Metacognitive Abstained Contract"
    canonical_scope_id: "memory-context/cm11-04-attention-budget-abstained"
    canonical_scope_keywords:
      - "cm11-04"
      - "attention-budget"
      - "abstained"
      - "metacognition"
      - "issue-3287"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/cm11-04-attention-budget-and-abstained-contract.md"
    en: null
    zh-CN: "docs/zh-CN/06-memory-context/cm11-04-attention-budget-and-abstained-contract.md"
---
# CM11-04 Attention-Degradation Budget and Metacognitive Abstained Contract

- Source: [Normative source specification](../../../06-memory-context/cm11-04-attention-budget-and-abstained-contract.md)
- Source revision: 60f58ab86880c2cc96b2557cab2ca652ee33bd7f
- Chinese counterpart: [CM11-04 Attention Degradation Budget and Metacognitive Abstained Contract](../../zh-CN/06-memory-context/cm11-04-attention-budget-and-abstained-contract.md)
- Status: Under-Review (CM11-04 P1 contract for Issue #3287; Owner A+F; preserves 24 architecture invariants I-01 through I-24).
- Owner: Session A (System Architecture) + Session F (Memory Context).

## 1. Governance Proxy vs. Runtime Attention-Degradation Budget (AC8)

Empirical evaluations—including Lost in the Middle (`arXiv:2307.03172`), RULER (`arXiv:2404.06654`), NoLiMa (`arXiv:2502.05167`), and Chroma Context Rot—demonstrate that nominal token capacity overstates effective reasoning accuracy as middle-zone occupancy and distractor ratio rise.

1. Context assembly MUST distinguish the governance fan-out cost proxy (`ATTENTION-COST-001`) from the runtime LLM attention-degradation budget (`AC8`) and MUST NOT treat raw context window size as a substitute for effective attention capacity.
2. Every runtime context budget configuration MUST declare four explicit `AC8` bounds: `effective_context_window_tokens`, `u_shaped_middle_zone_cap`, `max_distractor_ratio`, and `required_head_tail_anchor_slots`.
3. High-salience evidence and normative constraints MUST be placed within `required_head_tail_anchor_slots`, and assembled middle-zone tokens MUST NOT exceed `u_shaped_middle_zone_cap` or `max_distractor_ratio`.

## 2. Metacognitive Signal Propagation (Observer -> Activation -> Context)

Grounded in Self-RAG (`arXiv:2310.11511`), Adaptive-RAG (`arXiv:2403.14403`), and AbstentionBench (`arXiv:2506.09038`), confidence and sufficiency signals must remain explicit end-to-end rather than being inferred post-hoc from empty token buffers.

1. The `Observer -> Activation -> Context` pipeline MUST propagate `calibrated_confidence`, `evidence_sufficiency`, and `abstention_threshold` as explicit typed fields across every stage transition.
2. Downstream stages MUST NOT silently clamp, overwrite, or discard an upstream `calibrated_confidence` or `evidence_sufficiency` deficit without recording the stage boundary transition.

## 3. First-Class ContextOutcome::Abstained Contract (CM11-06 / COG-04)

1. Context assembly MUST return a first-class `ContextOutcome` enum consisting exclusively of `DELIVERED` or `Abstained { reason, missing_evidence_refs, calibrated_confidence, boundary_stage }`, aligned with `CM11-06` (`COG-04`).
2. Whenever `calibrated_confidence < abstention_threshold` or `evidence_sufficiency` fails under the `AC8` budget, the context stage MUST return `ContextOutcome::Abstained` and MUST NOT fabricate speculative summaries or silently downgrade `Abstained` into an empty `DELIVERED` payload.
3. Upon receiving `ContextOutcome::Abstained`, an orchestrator MAY initiate a bounded secondary retrieval pass with expanded scope, provided the retry budget is explicit and `ATTENTION-COST-001` limits are respected.

## 4. Read-Only Isolation and Invariant Preservation (I-07, I-08)

1. Enforcing `AC8` attention-degradation budgets or returning `ContextOutcome::Abstained` MUST NOT write to Canonical Memory (I-07) and MUST NOT mutate `ForgetFence` state or visibility guarantees (I-08).
2. This contract strictly preserves the 24 existing architecture invariants (I-01 through I-24) and introduces zero new invariants.
