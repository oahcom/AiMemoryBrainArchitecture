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
- Source revision: 3f069765b131bc34cbb562e0e3bd40483e84c8a1

## 1. Scope and Normative Authority

This normative contract resolves `SR22-03` (`I-12`, `I-13`, `I-14`, `I-20`, `I-22`, `I-23`, `I-24`) by defining a zero-LLM deterministic query routing matrix, an untrusted local query rewrite sandbox with HMAC-sealed authorization context, and routing quality calibration gates. Planned Stage-2 back-link anchors: `05-memory-runtime/retrieval-engine.md` (§7 Candidate Generation and Routing, §18 Dependencies and Open Questions) and `05-memory-runtime/runtime-overview.md` (§6 Routing / Scheduling, §18 Open Questions).

## 2. `DeterministicQueryRoutingMatrixContract` (`I-14`)

1. Routing MUST classify every valid query deterministically with zero LLM dependency into the closed 8-value `QueryRouteClass` enum using the strict precedence order (`P1` highest to `P8` lowest):

| Priority | `QueryRouteClass` | Deterministic Predicate |
| :--- | :--- | :--- |
| `P1` | `STRUCTURED_LOOKUP` | Exact record/ID/key lookup or structured filter-only query without free-text semantic intent. |
| `P2` | `PROVENANCE_EXPANSION` | Explicit citation, lineage, audit-chain, or source-evidence expansion predicate. |
| `P3` | `RELATION_TRAVERSAL` | Multi-hop graph edge, causal, or typed entity-relationship traversal predicate. |
| `P4` | `TEMPORAL` | Explicit time-range, as-of snapshot, recency window, or chronological sequence constraint. |
| `P5` | `ENTITY_CENTRIC` | Resolved canonical entity anchor(s) with attribute or dossier lookup predicates. |
| `P6` | `HYBRID` | Combines two or more independent retrieval signals (e.g., lexical terms plus semantic intent or structured filters). |
| `P7` | `LEXICAL` | Exact keyword, identifier, code symbol, or quoted phrase matching without semantic expansion. |
| `P8` | `SEMANTIC` | Pure natural-language conceptual similarity query when no higher-precedence predicate matches. |

2. **Tie-Breaking and Fail-Closed Fallback**:
   - When multiple predicates match simultaneously, the router MUST select the single lowest-ordinal (highest-precedence) `QueryRouteClass`.
   - Malformed, schema-invalid, or unscoped query envelopes MUST fail closed prior to routing with `ERR_INVALID_QUERY_ENVELOPE`.
   - Any valid scoped query matching no explicit predicate MUST deterministically fall back to `ROUTE_FALLBACK_LEXICAL` (executed as `P7 LEXICAL`).
3. Identical inputs MUST produce identical route plans; every route plan MUST carry an un-disableable `conflict_marker_channel` (`conflict_channel_enforced: true`, preserving `I-14`) and `explicit_filters_digest`.

## 3. `UntrustedLocalQueryRewriteSandboxContract` (`I-13`, `I-20`, `I-22`)

1. Local query rewriting MUST default to disabled (`enabled_by_default: false`).
2. **Cryptographic Sealing and Key Isolation**: Before invoking any rewriter, the runtime MUST seal `ImmutableAuthContext` (`scope_binding`, `permission_epoch`, `forget_fence_generation`, `hard_filters`, `original_query_digest`, `route_plan_digest`, `issued_at_utc`, `expires_at_utc`, `key_id`) with `auth_context_hmac = HMAC-SHA256(key_id, JCS(ImmutableAuthContext))` using RFC 8785 JSON Canonicalization Scheme (`JCS`). Signing keys MUST remain isolated in the trusted runtime keystore and MUST NEVER be exposed to the untrusted rewriter sandbox.
3. The rewriter sandbox MUST output strictly `INERT_TEXT_LIST_ONLY` (plain text candidate strings); mutating structured filters, authorization claims, or `QueryRouteClass` is strictly prohibited.
4. Rewriting is permanently disabled for `STRUCTURED_LOOKUP` and `PROVENANCE_EXPANSION`; `preserve_original_query: true` is mandatory on all rewrite-eligible routes.
5. **Independent Downstream Verification and Fail-Closed Semantics**: Downstream retrieval stages MUST independently verify `auth_context_hmac` in constant time and validate `expires_at_utc` before consuming any rewrite output. Resource caps (`max_rewritten_queries`, `max_rewrite_tokens`, `max_rewrite_latency_ms`) MUST be marked `TO_VALIDATE` (`I-22`). Any budget overflow, whitelist violation, exception, or invalid/expired `auth_context_hmac` MUST discard all rewrites and fall back fail-closed to `DETERMINISTIC_ORIGINAL_ONLY`; if the underlying authorization context itself is invalid, revoked, or expired, the runtime MUST reject the request with `SCOPE_DENIED`.

## 4. `RoutingQualityCalibrationContract`

- Calibration metrics (`route_precision`, `channel_recall_at_k`, `p95_routing_overhead_ms`) MUST be marked `TO_VALIDATE`.
- Hard invariant gates: `conflict_channel_preservation_rate == 100.0%` and `auth_context_immutability_rate == 100.0%`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR22-03-01` | All 8 `QueryRouteClass` decisions follow strict `P1..P8` precedence with lowest-ordinal tie-breaking, zero LLM dependency, `ERR_INVALID_QUERY_ENVELOPE` on malformed/unscoped envelopes, and `ROUTE_FALLBACK_LEXICAL` on unmatched valid queries. |
| `GATE-SR22-03-02` | `conflict_channel_enforced` remains `true` on every route (`I-14`). |
| `GATE-SR22-03-03` | `auth_context_hmac = HMAC-SHA256(key_id, JCS(ImmutableAuthContext))` is keystore-isolated and constant-time verified downstream; invalid/expired signature or filter/claim mutation discards rewrites to `DETERMINISTIC_ORIGINAL_ONLY`, and invalid/expired underlying auth context returns `SCOPE_DENIED`. |
| `GATE-SR22-03-04` | Rewriter activation is permanently rejected on `STRUCTURED_LOOKUP` and `PROVENANCE_EXPANSION`. |
| `GATE-SR22-03-05` | All uncalibrated quality, latency, and token thresholds carry explicit `TO_VALIDATE` markers (`I-22`). |
| `GATE-SR22-03-06` | Bilingual EN/zh-CN mirrors and Stage-1 zero-collision checks pass 100% (`I-23`, `I-24`). |
