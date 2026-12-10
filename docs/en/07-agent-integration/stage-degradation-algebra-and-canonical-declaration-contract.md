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
        - "07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of pure-architecture design specification (PG3-05); runtime conformance not yet executed."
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
    source: "07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
---

- Source: [Normative source specification](../../../07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)
- Source revision: 320eb04438c4b5ccd5354da93ee3404070c526e1

# Stage 0–3 Progressive Degradation Algebra, `CanonicalDeclarationDigest` (JCS+SHA-256), and Four-Field `ForgetFence` Delivery Carrier Contract

## 1. Scope, Owners & Standards

Closes L60 `OPEN / UNVERIFIED` in `07-agent-integration/delivery-replay-and-currentness.md` and formalizes Stage 0–3 degradation in `07-agent-integration/context-staging-and-cache-policy.md` (Issue `#3400` / `PG3-05`), preserving the 24-invariant ceiling (`I-01..I-24`). Owners: **Owner C** (delivery, cache policy, digest), **Owner G** (`WorkingContextView`, `I-07`/`I-08`/`I-19`), **Owner H** (idempotency status codes, `I-16`), **Owner D** & **Owner I** (`ForgetFenceCurrentnessCarrier`, `I-20`). Grounded in **RFC 8785 (JCS)**, **IETF `draft-ietf-httpapi-idempotency-key-header-09`**, Anthropic/OpenAI/vLLM prefix-caching specs, `arXiv:2510.15152`, and `arXiv:2609.04748`.

## 2. Stage 0–3 Degradation & Three-Tier Cache Policy

- **Thresholds & Hysteresis**: `S0_FULL_FIDELITY` (`U < 0.65`), `S1_COMPACT_TAIL` (`0.65 <= U < 0.80`), `S2_ANCHORED_SUMMARY` (`0.80 <= U < 0.92`), `S3_SKELETON_GUARD` (`U >= 0.92`). Multi-step drop allowed in 1 turn; upward recovery strictly single-step with `>= 0.10` hysteresis and 2 consecutive stable turns.
- **P0 Exemptions & Invariants**: `SAFETY_INVARIANT_ANCHOR`, `ACTIVE_FORGET_FENCE`, `UNRESOLVED_CONFLICT_NODE`, `P0_TASK_CONTRACT`; `> 85%` budget triggers `CONTEXT_BUDGET_EXHAUSTED_P0_OVERFLOW`. Every folded item retains `expansion_anchor_ref` and re-checks live `ForgetFence` on expansion (`I-19`/`I-20`); `canonical_mutation_attempted == false` (`I-07`), never triggers Forget (`I-08`).
- **Cache Tiers**: `High-Cache` (`>= 80%`), `Balanced` (`55%–80%`), `Low-Cache` (`< 40%` or `0%` audit mode). Forbids volatile metadata before cache breakpoints; emits `context.stage_transition.v1`.

## 3. `CanonicalDeclarationDigest` & Four-Field `ForgetFenceCurrentnessCarrier`

- **6-Step Digest**: Whitelist 9 fields -> strip transport/cache hints (`idempotency_key`, `correlation_id`, `trace_id`, `retry_attempt`, `sent_at_utc`), reject `NaN`/duplicate keys -> UTC ms + `SET` sort -> RFC 8785 JCS -> prefix `aimba:canonical-decl:v1\n` -> `sha256:<64-hex>`. Composite key `(tenant_id, principal_id, operation_type, idempotency_key)` yields `NEW_EXECUTION` / `409 IN_FLIGHT_CONFLICT` / `422 IDENTITY_CONFLICT` / `DUPLICATE`.
- **4-Field Carrier**: `fence_epoch` (`uint64`), `fence_watermark_seq` (`uint64`), `tombstone_set_digest` (`sha256:<64-hex>`), `fence_issued_at_utc` (RFC 3339 ms). If `DUPLICATE` has `C_receipt < C_live`, blind replay is forbidden: re-filter + re-stamp `C_live` or fail closed with `RECEIPT_SUPERSEDED_BY_FORGET_FENCE`; missing/invalid fields fail closed with `FORGET_FENCE_CARRIER_INVALID`.

## 4. Acceptance Gates (`GATE-INT-STG-01..06`)

- `GATE-INT-STG-01`: Stage 0–3 deterministic transitions, `>= 0.10` hysteresis, single-step recovery.
- `GATE-INT-STG-02`: `I-07`/`I-08`/`I-19` bindings, 4 P0 exemptions, `100%` `expansion_anchor_ref`.
- `GATE-INT-STG-03`: `High-Cache` cross-turn prefix hash stability (zero volatile prefix metadata).
- `GATE-INT-STG-04`: Cross-language bit-identical JCS+SHA-256 digest & invalid-input rejection.
- `GATE-INT-STG-05`: `DUPLICATE` / `422` / `409` & cross-tenant composite-key isolation.
- `GATE-INT-STG-06`: 4-field carrier anti-resurrection replay, Fail-Closed validation, Owner C/G/H/D/I boundaries, bilingual parity, 24-invariant ceiling preserved.
