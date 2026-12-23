---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3400"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3400 PG3-05 Stage 0-3 degradation algebra, JCS+SHA-256 CanonicalDeclarationDigest, and ForgetFenceCurrentnessCarrierV1 carrier contract; pending ratification."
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
    source: "07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
    en: null
    zh-CN: "docs/zh-CN/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md"
---
# Stage 0-3 Degradation Algebra, CanonicalDeclarationDigest, and ForgetFence Carrier Contract

- Source: [Normative source specification](../../../07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)
- Source revision: 2f3be71b03be34040a0de2c56aba8bec19dc9cca
- Chinese counterpart: [Stage 0-3 渐进降级代数、CanonicalDeclarationDigest 与 ForgetFenceCurrentnessCarrierV1 载体契约](../../zh-CN/07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md)

**Authority & Scope:** Agent Integration contract under `07-agent-integration/` tracking Issue #3400 (related: #1871). **Owner C (Agent Integration)** owns integration delivery, cache tiering, and `CanonicalDeclarationDigest`; **Owner G (Memory Context)** owns `WorkingContextView` Stage 0–3 projection degradation (`I-07`/`I-08`/`I-19`); **Owner H (BMCP Protocol)** owns idempotency wire status codes (`I-16`); **Owner D (Canonical Memory / Forget Fence Authority)** and **Owner I (Security Governance)** own atomic advancement and issuance of `ForgetFenceCurrentnessCarrierV1` (`I-20`). This file is standalone and zero-collision with `context-staging-and-cache-policy.md` and `delivery-replay-and-currentness.md`.

## 1. Stage 0–3 Progressive Degradation State Machine & Cache Policy

1. **Deterministic Thresholds & Hysteresis:** Given context budget utilization $U \in [0, 1]$, projection MUST transition deterministically across `S0_FULL_FIDELITY` ($U < 0.65$), `S1_COMPACT_TAIL` ($0.65 \le U < 0.80$), `S2_ANCHORED_SUMMARY` ($0.80 \le U < 0.92$), and `S3_SKELETON_GUARD` ($U \ge 0.92$). Multi-stage degradation in a single turn MAY occur, whereas upward recovery MUST be single-step only and MUST satisfy a `>= 0.10` hysteresis margin across 2 consecutive stable turns.
2. **P0 Exemptions & Invariant Binding (`I-07`/`I-08`/`I-19`):** Four P0 classes (`SAFETY_INVARIANT_ANCHOR`, `ACTIVE_FORGET_FENCE`, `UNRESOLVED_CONFLICT_NODE`, `P0_TASK_CONTRACT`) MUST NOT be dropped; if P0 items exceed 85% of budget, the projection MUST fail-closed with `CONTEXT_BUDGET_EXHAUSTED_P0_OVERFLOW`. Every compacted item MUST retain an `expansion_anchor_ref` and MUST re-validate the live `ForgetFence` upon expansion (`I-19`/`I-20`). Staging transitions MUST maintain `canonical_mutation_attempted == false` (`I-07`) and MUST NOT trigger Forget operations (`I-08`).
3. **Three-Tier Cache Policy Trade-offs:** Given observed prefix cache hit rate $H \in [0\%, 100\%]$, implementations MUST select one declared policy aligned with Issue #3400 thresholds: `High-Cache` ($H \in [80\%, 100\%]$, `tools -> system -> messages` ordering), `Balanced` ($H \in [55\%, 80\%)$), or `Low-Cache` ($H < 40\%$, including `0%` deterministic audit mode; observations in the transitional hysteresis band $H \in [40\%, 55\%)$ default to `Low-Cache` unless held in `Balanced` by hysteresis). Volatile metadata (timestamps, `correlation_id`, nonces) MUST NOT be injected ahead of the prefix cache breakpoint. Every stage transition MUST emit `context.stage_transition.v1`.

## 2. `CanonicalDeclarationDigest` Six-Step Deterministic Pipeline

To close the `OPEN / UNVERIFIED` specification in `delivery-replay-and-currentness.md` (L60), implementations MUST compute `CanonicalDeclarationDigest` using six deterministic steps aligned with RFC 8785 (JCS) and IETF `Idempotency-Key`:
1. **Allowlist Projection:** Include only `schema_version`, `operation_type`, `tenant_id`, `namespace_id`, `target_entity_ref`, `mutation_payload`, `policy_constraints`, `expected_precondition_version`, and `forget_fence_carrier`.
2. **Denylist Stripping & Validation:** Strip transport/cache hints (`idempotency_key`, `correlation_id`, `trace_id`, `retry_attempt`, `sent_at_utc`) and MUST reject `NaN`, `Infinity`, or duplicate object keys.
3. **Value Normalization:** Normalize timestamps to UTC milliseconds and sort `SET`-typed arrays lexicographically.
4. **RFC 8785 JCS Serialization:** Serialize via IEEE 754 shortest round-trip and UTF-16 code-unit key ordering.
5. **Domain Separation:** Prepend the exact ASCII prefix `aimba:canonical-decl:v1\n`.
6. **SHA-256 Digest:** Output `sha256:<64-hex>`.

Using the canonical 6-tuple idempotency identity `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (`#3324` / `#4244` SSOT; `principal_id` is verified via Owner I authorization rather than collapsing `owner_id`/`namespace`/`schema_major`), handlers MUST classify requests deterministically as `NEW_EXECUTION`, `409 IN_FLIGHT_CONFLICT`, `422 IDENTITY_CONFLICT` (digest mismatch), or `DUPLICATE` (`I-16`).

## 3. `ForgetFenceCurrentnessCarrierV1` & No-Resurrection Rule

1. **Sole Normative Carrier (`01-system-architecture/system-boundaries.md` §14.1):** `ForgetFenceCurrentnessCarrierV1` is the only normative currentness carrier: the Owner D cursor tuple `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` inside a DSSE + RFC 8785 JCS signed proof envelope with `proof_schema_version = "aimba.forget.fence.proof.v1"`, `d_authority_id`, `fence_issued_at_utc` (RFC 3339 UTC), `proof_digest_sha256`, and `i_anchor_ref` referencing Owner I's durable anti-rollback anchor. `target_set_digest` MUST be lowercase 64-hex `SHA256(JCS(sorted_unique(canonical_target_refs)))` over the deduplicated canonical `TypedObjectRef` strings sorted lexicographically by UTF-8 code unit; `lineage_manifest_digest` MUST NOT substitute. The retired legacy four-field carrier names (`fence_epoch`, `fence_watermark_seq`, `tombstone_set_digest`) are deprecated non-normative aliases mapped 1-to-1 to `ForgetFenceCurrentnessCarrierV1` and MUST NOT be emitted as competing wire schemas; `fence_issued_at_utc` is retained only as the §14.1 envelope field. Missing, malformed, mismatched, or unverified carrier/digest MUST fail-closed with `FORGET_FENCE_CARRIER_INVALID` (`I-20`).
2. **No-Resurrection on `DUPLICATE` Replay:** When a cached `DUPLICATE` receipt carries $C_{\text{receipt}} \prec C_{\text{live}}$, handlers MUST NOT blindly replay forgotten entities; handlers MUST re-filter against $C_{\text{live}}$ and re-stamp $C_{\text{live}}$, or MUST fail-closed with `RECEIPT_SUPERSEDED_BY_FORGET_FENCE`.

## 4. Falsifiable Acceptance Gates (`GATE-INT-STG-01..06`)

| Gate ID | Verification Target | Pass Condition |
|---|---|---|
| `GATE-INT-STG-01` | Stage 0–3 transitions & hysteresis | Deterministic thresholds; single-step recovery with `>= 0.10` margin and 2-turn stability |
| `GATE-INT-STG-02` | `I-07`/`I-08`/`I-19` & P0 overflow | `canonical_mutation_attempted == false`; zero Forget triggers; 100% `expansion_anchor_ref`; fail-closed at `> 85%` P0 |
| `GATE-INT-STG-03` | Prefix cache stability | Zero volatile metadata before cache breakpoint; `context.stage_transition.v1` emitted |
| `GATE-INT-STG-04` | `CanonicalDeclarationDigest` parity | Cross-runtime bit-exact RFC 8785 JCS + `sha256:<64-hex>`; `NaN`/duplicate keys rejected |
| `GATE-INT-STG-05` | Composite idempotency classification | `NEW_EXECUTION`, `409 IN_FLIGHT_CONFLICT`, `422 IDENTITY_CONFLICT`, `DUPLICATE` with tenant isolation |
| `GATE-INT-STG-06` | `ForgetFenceCurrentnessCarrierV1` & no-resurrection | Missing/invalid carrier or digest -> `FORGET_FENCE_CARRIER_INVALID`; stale receipt -> re-filtered or `RECEIPT_SUPERSEDED_BY_FORGET_FENCE` |
