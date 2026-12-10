---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_scope_id: "memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "deterministic-query-routing-and-untrusted-rewrite-isolation-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md"
---

# Deterministic Query Routing Matrix and Untrusted Local Rewrite Sandbox Isolation Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md](../../../05-memory-runtime/deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md)
- Source revision: 4273ec8e78a8f566e39b9e6e29cdf809ed2ee28e

## 1. Scope and Normative Authority

This normative contract resolves `SR22-03` (`I-12`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`) by defining a zero-LLM deterministic query routing matrix, an untrusted local query rewrite sandbox with HMAC-sealed authorization context, and routing quality calibration gates. Planned Stage-2 back-link anchors: `05-memory-runtime/retrieval-engine.md` (L106, L147) and `05-memory-runtime/runtime-overview.md` (L86, L146).

## 2. `DeterministicQueryRoutingMatrixContract` (`I-14`)

1. Routing MUST classify every query deterministically with zero LLM dependency into the closed 8-value `QueryRouteClass` enum:
   `STRUCTURED_LOOKUP`, `ENTITY_CENTRIC`, `LEXICAL`, `SEMANTIC`, `TEMPORAL`, `RELATION_TRAVERSAL`, `PROVENANCE_EXPANSION`, `HYBRID`.
2. Identical inputs MUST produce identical route plans; every route plan MUST carry an un-disableable `conflict_marker_channel` (`conflict_channel_enforced: true`, preserving `I-14`) and `explicit_filters_digest`.

## 3. `UntrustedLocalQueryRewriteSandboxContract` (`I-13`, `I-20`, `I-22`)

1. Local query rewriting MUST default to disabled (`enabled_by_default: false`).
2. Before invoking any rewriter, the runtime MUST seal `ImmutableAuthContext` (`scope_binding`, `permission_epoch`, `forget_fence_generation`, `hard_filters`, `auth_context_hmac`).
3. The rewriter sandbox MUST output strictly `INERT_TEXT_LIST_ONLY` (plain text candidate strings); mutating structured filters, authorization claims, or `QueryRouteClass` is strictly prohibited.
4. Rewriting is permanently disabled for `STRUCTURED_LOOKUP` and `PROVENANCE_EXPANSION`; `preserve_original_query: true` is mandatory on all rewrite-eligible routes.
5. Resource caps (`max_rewritten_queries`, `max_rewrite_tokens`, `max_rewrite_latency_ms`) MUST be marked `TO_VALIDATE` (`I-22`); any budget overflow, HMAC/whitelist failure, or exception MUST fail closed to `DETERMINISTIC_ORIGINAL_ONLY`.

## 4. `RoutingQualityCalibrationContract`

- Calibration metrics (`route_precision`, `channel_recall_at_k`, `p95_routing_overhead_ms`) MUST be marked `TO_VALIDATE`.
- Hard invariant gates: `conflict_channel_preservation_rate == 100.0%` and `auth_context_immutability_rate == 100.0%`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR22-03-01` | All 8 `QueryRouteClass` decisions are 100% deterministic with zero LLM dependency. |
| `GATE-SR22-03-02` | `conflict_channel_enforced` remains `true` on every route (`I-14`). |
| `GATE-SR22-03-03` | Any rewrite attempt to alter `ImmutableAuthContext` or inject filter predicates is blocked by HMAC/whitelist and falls back to `DETERMINISTIC_ORIGINAL_ONLY`. |
| `GATE-SR22-03-04` | Rewriter activation is permanently rejected on `STRUCTURED_LOOKUP` and `PROVENANCE_EXPANSION`. |
| `GATE-SR22-03-05` | All uncalibrated quality, latency, and token thresholds carry explicit `TO_VALIDATE` markers (`I-22`). |
| `GATE-SR22-03-06` | Bilingual EN/zh-CN mirrors and Stage-1 zero-collision checks pass 100% (`I-23`, `I-24`). |
