---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: "Owner C (Agent Integration) / Owner G (Memory Context) / Owner H (BMCP Protocol) / Owner D (Canonical Memory) / Owner I (Security Governance)"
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
        - "Issue #3400 (PG3-05): Stage 0-3 progressive degradation algebra, CanonicalDeclarationDigest (JCS+SHA-256), and 4-field ForgetFence carrier"
        - "07-agent-integration/context-staging-and-cache-policy.md"
        - "07-agent-integration/delivery-replay-and-currentness.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture design specification (PG3-05); runtime conformance not yet executed."
    usage_status: Active
    modification_status: Unchanged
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
    en: "docs/en/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
---

# Stage 0–3 Progressive Degradation Algebra, `CanonicalDeclarationDigest` (JCS+SHA-256), and Four-Field `ForgetFence` Delivery Carrier Contract

> **Status**: `Draft` / `Unverified` (Pure-Architecture Normative Contract for Issue `#3400` / `PG3-05`)
> **Authority Scope**: Standalone zero-collision specification closing L60 `OPEN / UNVERIFIED` in `07-agent-integration/delivery-replay-and-currentness.md` and formalizing Stage 0–3 degradation in `07-agent-integration/context-staging-and-cache-policy.md`. Preserves the 24-invariant ceiling (`I-01..I-24`).
> **Ownership**: **Owner C** (integration delivery, cache tiers, `CanonicalDeclarationDigest`), **Owner G** (`WorkingContextView` Stage 0–3 projection, `I-07`/`I-08`/`I-19`), **Owner H** (idempotency wire status & envelope, `I-16`), **Owner D** & **Owner I** (atomic `ForgetFenceCurrentnessCarrier` advancement & policy audit, `I-20`).

## 1. External Standards & Empirical Grounding

- **RFC 8785 (JCS) & IETF `draft-ietf-httpapi-idempotency-key-header-09`**: I-JSON, IEEE 754 shortest round-trip serialization, UTF-16 code-unit key sorting; §2.4 fingerprint matching (`409` in-flight conflict, `422` payload conflict) and §5 composite-key isolation.
- **Inference Prefix Caching Evidence**: Anthropic Prompt Caching (`tools -> system -> messages`, 90%–97.5% read cost reduction), OpenAI Prompt Caching & Cookbook 201 (up to 80% TTFT reduction; warns mid-prefix compaction destroys hit rate), vLLM Automatic Prefix Caching (chained block hashing), Tail-Optimized Caching (`arXiv:2510.15152`), and Quantization Amplifies Cache-Induced Divergence (`arXiv:2609.04748`).

## 2. Stage 0–3 Progressive Degradation State Machine & Cache Policy (`I-07`/`I-08`/`I-19`)

- **Deterministic Thresholds & Hysteresis**: Budget utilization `U` maps to `S0_FULL_FIDELITY` (`U < 0.65`), `S1_COMPACT_TAIL` (`0.65 <= U < 0.80`), `S2_ANCHORED_SUMMARY` (`0.80 <= U < 0.92`), and `S3_SKELETON_GUARD` (`U >= 0.92`). Single-turn multi-stage downward degradation is allowed; upward recovery is strictly single-step (`S_k -> S_{k-1}`) requiring `>= 0.10` hysteresis margin AND 2 consecutive stable turns.
- **Protected P0 Exemptions & Invariant Bindings**: Four classes are exempt from folding: `SAFETY_INVARIANT_ANCHOR`, `ACTIVE_FORGET_FENCE`, `UNRESOLVED_CONFLICT_NODE`, and `P0_TASK_CONTRACT`. If P0 exceeds `85%` of budget, fail closed with `CONTEXT_BUDGET_EXHAUSTED_P0_OVERFLOW`. Every folded item MUST carry `expansion_anchor_ref` and re-check live `ForgetFence` upon expansion (`I-19`/`I-20`). Degradation enforces `canonical_mutation_attempted == false` (`I-07`) and never triggers Forget (`I-08`).
- **Three-Tier Cache Policy & Telemetry**: `High-Cache` (`>= 80%` prefix hit), `Balanced` (`55%–80%`), and `Low-Cache` (`< 40%` or `0%` deterministic audit mode). Volatile metadata (timestamps, `correlation_id`, nonces) MUST NOT be injected before cache breakpoints. Every transition emits a `context.stage_transition.v1` audit event.

## 3. `CanonicalDeclarationDigest` Six-Step Pipeline (`I-16`)

1. **Whitelist Projection**: Include strictly `schema_version`, `operation_type`, `tenant_id`, `namespace_id`, `target_entity_ref`, `mutation_payload`, `policy_constraints`, `expected_precondition_version`, and `forget_fence_carrier`.
2. **Blacklist Stripping & Validation**: Strip transport/cache hints (`idempotency_key`, `correlation_id`, `trace_id`, `retry_attempt`, `sent_at_utc`); reject `NaN`, `Infinity`, and duplicate JSON keys.
3. **Value Normalization**: Normalize timestamps to UTC milliseconds and sort `SET`-typed arrays deterministically.
4. **RFC 8785 JCS**: Canonicalize JSON per RFC 8785.
5. **Domain Separation**: Prepend literal ASCII prefix `aimba:canonical-decl:v1\n`.
6. **Digest & Composite Key**: Compute `sha256:<64-hex>`. Composite key `(tenant_id, principal_id, operation_type, idempotency_key)` deterministically resolves `NEW_EXECUTION`, `409 IN_FLIGHT_CONFLICT`, `422 IDENTITY_CONFLICT`, or `DUPLICATE`.

## 4. Four-Field `ForgetFenceCurrentnessCarrier` & Anti-Resurrection Replay (`I-20`)

- **Exact Four Fields**: `fence_epoch` (`uint64`), `fence_watermark_seq` (`uint64`), `tombstone_set_digest` (`sha256:<64-hex>`), and `fence_issued_at_utc` (RFC 3339 ms).
- **Anti-Resurrection Replay Invariant**: On `DUPLICATE`, if the cached receipt carrier lags live state (`C_receipt < C_live`), blind replay of potentially forgotten entities is strictly forbidden; the system MUST either re-filter against `C_live` and re-stamp `C_live`, or fail closed with `RECEIPT_SUPERSEDED_BY_FORGET_FENCE`. Missing fields or digest mismatch MUST fail closed with `FORGET_FENCE_CARRIER_INVALID`.

## 5. Falsifiable Acceptance Gates (`GATE-INT-STG-01..06`)

- **`GATE-INT-STG-01`**: Verify Stage 0–3 deterministic transitions, `>= 0.10` hysteresis, 2-turn stability, and single-step upward recovery (zero oscillation).
- **`GATE-INT-STG-02`**: Verify `I-07`/`I-08`/`I-19` bindings, 4 P0 exemptions, `85%` P0 overflow Fail-Closed, and `100%` `expansion_anchor_ref` coverage.
- **`GATE-INT-STG-03`**: Verify `High-Cache` cross-turn prefix hash stability (zero volatile metadata before cache breakpoints).
- **`GATE-INT-STG-04`**: Verify cross-language bit-identical `CanonicalDeclarationDigest` (JCS+SHA-256) and rejection of `NaN`/duplicate keys.
- **`GATE-INT-STG-05`**: Verify `DUPLICATE`, `422 IDENTITY_CONFLICT`, `409 IN_FLIGHT_CONFLICT`, and cross-tenant composite-key isolation.
- **`GATE-INT-STG-06`**: Verify 4-field `ForgetFenceCurrentnessCarrier` anti-resurrection replay, `FORGET_FENCE_CARRIER_INVALID` Fail-Closed, Owner C/G/H/D/I boundaries, bilingual parity, and 24-invariant ceiling preserved.
