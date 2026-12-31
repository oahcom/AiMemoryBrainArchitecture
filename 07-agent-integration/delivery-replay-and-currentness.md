---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "ccbb8a24de73572a5e6119109a902d02b9196e85ce304b5892f5848120d310fe"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner stage/degradation direction, 2026-12-01"
        - "Owner C/G/H joint design-direction approval 2026-12-02 (invariants approved; OPEN implementation details & verification remain Unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Layer-A convergence update submitted under Issue #3124 (2026-12-09, Pending-Reapproval; historical approved_version preserved); Layer-B external validator/trust sign-off and H36 test gating remain decoupled under parent #1871."
    usage_status: "Active"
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
    canonical_status: Canonical
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: "agent-integration/delivery-replay-and-currentness"
    canonical_scope_keywords:
      - "replay-disposition"
      - "forget-fence"
      - "currentness"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: Normative
---

# Delivery, Replay, and Currentness Contract

## 1. Scope and non-claims

- **CANDIDATE:** This document proposes delivery replay disposition, delivery-side ForgetFence currentness carriage, and Stage-transition evidence requirements.
- **PENDING REAPPROVAL (Issue #3124 Layer-A Convergence Update):** Prior version `v1.0.0` was ratified as `Approved / Verified / Canonical / Normative`; the Issue #3124 Layer-A delivery, replay, and currentness convergence additions are currently in `Pending-Reapproval` (`approval_applicability: Not-Applicable-To-Current-Version` per frontmatter) awaiting formal re-ratification. This document does not declare runtime implementation completion, and Layer-B external runtime/trust verification remain decoupled under `#1871`.
- **PENDING REAPPROVAL (Issue #3124 Layer-A Convergence Update):** `usage_status: Active` reflects that this document is the active `Canonical / Normative` working reference while the Issue #3124 Layer-A convergence additions remain in `Pending-Reapproval` (`Not-Applicable-To-Current-Version` per frontmatter) pending formal re-ratification; downstream runtime implementation and Layer-B verification remain tracked separately.
- **CANDIDATE:** This document does not redefine ownership, schemas, or field semantics established by authoritative contracts.
- **CANDIDATE:** Stage definitions, CapabilityTier, ContextTier, cache degradation, eviction costs, and recall behavior remain governed by `context-staging-and-cache-policy.md`.

## 2. Duplicate submission and replay disposition

**CANDIDATE:** The following rules define mutually exclusive outcomes. A submission MUST first be classified by idempotency identity and canonical declaration; an H-specific receipt rule MUST NOT create a second processing path for the same classification.

| Condition | Classification | Required disposition |
|---|---|---|
| Same idempotency identity; same canonical declaration | Duplicate replay | Return a `DUPLICATE` receipt referencing the original operation and its outcome. Do not create another logical operation or execute another side effect. |
| Same idempotency identity; different canonical declaration | Identity conflict | Reject explicitly. Preserve evidence of both declarations. Do not overwrite the original binding or execute the conflicting operation. |
| Different idempotency identities; same correlation ID | Correlation reuse | Treat as distinct operations unless an independently established H rule requires rejection. Correlation ID alone never establishes identity. |

**CANDIDATE:** A canonical declaration is the complete, immutable, effect-determining request declaration associated with an idempotency identity. Its comparison MUST include, at minimum, operation kind, authority, tenant/scope, target-set binding, and the canonical payload or parameter declaration that determines the requested effect. Any additional effect-determining field MUST also participate; transport-only metadata, receipt metadata, and correlation ID MUST NOT participate unless independently declared effect-determining by an approved contract.

**CANDIDATE:** Equality means equality of the canonical declaration, not similarity of intent or equality of selected fields. The proposed comparison is deterministic canonical serialization followed by exact byte equality, or equality of a collision-resistant digest backed by the canonical declaration. Serialization rules, field encoding, normalization, digest algorithm, and schema version remain **OPEN / UNVERIFIED** pending owner definition. Implementations MUST NOT silently choose different normalization rules.

**DECIDED (`#3324` / `#4244` 6-Tuple SSOT):** The canonical idempotency identity is the 6-tuple `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` (`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 & `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` §3.1). All six dimensions participate in identity comparison under their owner-defined canonical representations. `key_profile` is a Stage-2 validation profile (not a tuple dimension), and Agent and Session remain request/authorization attributes rather than implicit identity dimensions.

**CANDIDATE:** For an equal identity and equal declaration, `DUPLICATE` is the single proposed replay disposition: return a receipt identifying the original operation and its original outcome, without repeating its side effect. It MUST NOT create a second logical operation. Whether the receipt contains the original result inline or only an immutable result reference is **OPEN**.

**CANDIDATE:** For an equal identity and unequal declaration, reject as an identity conflict; do not return a successful duplicate receipt. The evidence for the original and conflicting declarations MUST remain distinguishable.

**OPEN / UNVERIFIED:** The authoritative basis and exact applicability of H rules, including any H-specific receipt requirements and correlation-reuse rejection rules, have not been established here. H rules MUST be identified by an approved source and version before implementation or normative adoption. They MUST NOT be inferred from branch behavior.

**CANDIDATE:** A correlation ID associates a request with its response or receipt. It is not an idempotency key and MUST NOT replace the canonical 6-tuple `HIdempotencyIdentity`. Reuse across different identities is not, by itself, proof of duplicate submission.

## 3. Delivery-side ForgetFence currentness carrier

**RESOLVED (`#4464` Convergence Addendum below / `01-system-architecture/system-boundaries.md` §14.1):** `ForgetFenceCurrentnessCarrierV1` is the sole normative carrier, and its proof schema (`aimba.forget.fence.proof.v1`) with `target_set_digest` canonicalization are frozen by §14.1. The CANDIDATE/OPEN wording retained in this section records pre-freeze design history only; where it conflicts with §14.1 or the Convergence Addendum, §14.1 and the Convergence Addendum control.

**CANDIDATE:** The proposed delivery/application boundary MUST eventually carry the following four D-owned ForgetFence currentness references in both the delivery payload and resulting Applied evidence:

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

**CANDIDATE:** These are references to D-owned evidence and fields. This proposal does not redefine their schemas, transfer their ownership, or authorize delivery-side generation or modification of that evidence.

**CANDIDATE:** The four-field currentness carrier is **NOT IMPLEMENTED**. Neither the presence of a branch-local comparison module nor the existence of witness types establishes that the four references are present in delivery payloads, Applied evidence, snapshots, or persistent storage.

**CANDIDATE:** Before delivery or application is authorized, a consumer would need to resolve the proof and digest, verify namespace and operation applicability, bind the actual target set to the proof, and establish generation currentness. Missing, stale, rejected, expired, unresolvable, or unavailable evidence MUST fail closed. Previous snapshots, last-known-good snapshots, and cached Fence state MUST NOT silently substitute for current evidence.

**CANDIDATE:** The target set MUST be the exact set of targets affected by the operation. The proposed binding is a digest over a canonical representation of the complete target set, with deterministic ordering, duplicate handling, and identifier encoding. The consumer MUST compare the operation's target-set digest with the proof's target-set digest; `lineage_manifest_digest` MUST NOT substitute for this binding.

**OPEN / UNVERIFIED:** Target identifier semantics, canonical ordering, duplicate handling, serialization, digest algorithm, and the authoritative proof schema have not been established by this proposal. These details require an owner-approved definition.

**CANDIDATE:** The referenced #2022 document's §1.3 conditions 1–8 are candidate consumer-closure criteria only. Its `Draft / Unverified / Non-Canonical` status is unchanged; those conditions are not an approved or satisfied contract.

## 4. Current crate boundaries and non-claims

- **CANDIDATE:** Branch `feat/agent-integration-h-replay-alignment`, HEAD `44a221ff46`, contains `crates/agent-integration/src/currentness.rs`. Its reported public surface includes `FenceGeneration(u64)`, `FenceRef`, `CurrentnessWitness`, `CurrentnessVerdict::{Current, Stale, Unknown}`, and `require_current`.
- **CANDIDATE:** The module provides algebraic generation comparison and witness validation only. It does not implement the four-field delivery carrier, proof resolution, persistence, target-set binding, an ordered end-to-end consumer verification sequence, or the complete ForgetFence protection guarantee.
- **CANDIDATE:** Different authority or scope produces `Unknown`; equal generations produce `Current`; a lower observed generation produces `Stale`; a higher observed generation produces `Unknown`. `require_current` rejects both `Stale` and `Unknown`.
- **CANDIDATE:** These branch-local capabilities MUST NOT be represented as capabilities available on `main`, or as completion of the delivery/application currentness contract.
- **CANDIDATE:** `context_version` revocation tests and ForgetFence generation comparison concern distinct generation domains. Evidence of a `context_version` jump, rollback, or post-forget revocation MUST NOT substitute for ForgetFence proof, namespace, target-set, or generation evidence.
- **OPEN / UNVERIFIED:** The branch-local API, implementation behavior, and test coverage require independent verification. No broader implementation or security guarantee is claimed.

## 5. Stage-transition evidence

- **CANDIDATE:** A Stage-transition evidence record MUST identify `entry_id`, `from_stage`, `to_stage`, transition signal, transition reason, `policy_tier`, before/after `content_hash`, resulting `context_version`, `loss_or_omission`, and an idempotency key.
- **CANDIDATE:** `transition_reason` is the explicit, auditable explanation of why the transition was selected. It MUST be distinguishable from the triggering signal: the signal records the observed input; the reason records the policy interpretation and transition rationale.
- **OPEN / UNVERIFIED:** The permitted signal vocabulary, reason vocabulary, reason schema, and mandatory reason fields require owner definition.
- **CANDIDATE:** `loss_or_omission` MUST explicitly declare whether the transition loses, omits, truncates, or relocates content or evidence. A no-loss transition MUST carry an explicit no-loss declaration; absence of a declaration MUST NOT mean no loss.
- **OPEN / UNVERIFIED:** The declaration's exact schema, affected-content granularity, evidence references, and verification procedure remain undefined.
- **CANDIDATE:** The proposed Stage 3 exit representation is `removed` plus a tombstone. This is a **CANDIDATE REPRESENTATION**, not an adopted schema or an implementation claim. It means removal from the active projection, not Forget or deletion of canonical memory. Canonical memory and its evidence remain unchanged and retained.
- **CANDIDATE:** A transition commit MUST atomically publish the resulting ContextSnapshot, its operation record, and the new `context_version`. The operation record MUST be associated with that exact resulting version. A partially committed state in which the transition is visible without its evidence, or evidence is visible without its resulting snapshot version, MUST NOT be accepted.
- **CANDIDATE:** The proposed commit uses the predecessor `context_version` as a concurrency precondition. On successful commit, the resulting version advances according to the owner-defined version rule exactly once for that committed transition. A failed or conflicting commit MUST publish neither a partial transition nor a partially advanced version.
- **OPEN / UNVERIFIED:** The version increment rule, transaction boundary, compare-and-swap mechanism, and crash-recovery behavior require owner definition and implementation verification.
- **CANDIDATE:** The idempotency key MUST identify one logical transition attempt within an owner-defined namespace. A retry with the same key and same canonical transition declaration MUST resolve to the original committed result; the same key with a different declaration MUST be rejected. Its namespace tuple, declaration fields, encoding, and retention period remain **OPEN / UNVERIFIED**.
- **CANDIDATE:** The current `memory-context` crate does not implement this proposed Stage-transition evidence surface.
- **CANDIDATE:** Stage definitions, Cache Policy Tiers, CapabilityTier, ContextTier, degradation, eviction costs, and recall remain governed by `context-staging-and-cache-policy.md`.

## 6. Relationship to the sibling applied-evidence contract

- **CANDIDATE:** `applied-evidence-contract.md` is a separate sibling normative contract that retains a historical `approved_version` content-hash pin while its current frontmatter records `decision_status: Under-Review`, `modification_status: Pending-Reapproval`, and `approval_applicability: Not-Applicable-To-Current-Version`.
- **PENDING REAPPROVAL (Issue #3124 Layer-A Convergence Update):** While prior version `v1.0.0` of this document was ratified as `Approved / Verified / Canonical / Normative` and the Issue #3124 Layer-A convergence additions remain in `Pending-Reapproval` (`Not-Applicable-To-Current-Version` per frontmatter), this document MUST NOT extend, override, supplement, or implicitly modify the separate `applied-evidence-contract.md` scope, field definitions, ownership, requirements, approval status, approval applicability, or historical content-hash pin. Remaining CANDIDATE or OPEN items below do not amend `applied-evidence-contract.md`.
- **CANDIDATE:** Within its owned Applied-evidence scope, `applied-evidence-contract.md` (and any separately approved contract) takes precedence in any conflict. This document MUST NOT be used to weaken, bypass, reinterpret, or silently amend its requirements.
- **CANDIDATE:** Any proposed change to `applied-evidence-contract.md` requires its own explicit owner decision and applicable approval process. Merely referencing, implementing, or adopting a candidate idea from this document does not amend `applied-evidence-contract.md` or alter its `Under-Review` / `Pending-Reapproval` status.
- **CANDIDATE:** No candidate statement in this document creates normative authority over `applied-evidence-contract.md` or any separately approved contract.

## 7. Decision status

- **OPEN:** H rule provenance, version, applicability, and receipt-specific requirements.
- **OPEN:** Canonical declaration schema, canonical equality procedure, and DUPLICATE receipt result-reference behavior.
- **OPEN (implementation and verification only):** Persistence, resolution, and end-to-end consumer verification of the §14.1-frozen `ForgetFenceCurrentnessCarrierV1`; the carrier schema and `target_set_digest` canonicalization are frozen by `01-system-architecture/system-boundaries.md` §14.1 and the `#4464` Convergence Addendum below.
- **OPEN:** Branch-local currentness API verification and any broader ForgetFence protection claims.
- **OPEN:** Transition signal/reason definitions, loss declaration schema, Stage 3 representation, atomic commit protocol, and `context_version` advancement rule.
- **OPEN:** Stage-transition idempotency namespace, canonical declaration, encoding, and retention.
- **PENDING REAPPROVAL (Issue #3124 Layer-A Convergence Update):** Prior version `v1.0.0` was ratified as `Approved / Normative / Canonical`; the Issue #3124 Layer-A delivery, replay, and currentness convergence additions below are currently in `Pending-Reapproval` (`Not-Applicable-To-Current-Version` per frontmatter) awaiting formal re-ratification. Layer-B external runtime and trust verification remain decoupled under `#1871`.

<!-- BEGIN:ISSUE-3124-C2-DELIVERY-REPLAY -->
## Delivery, Replay, and Currentness Convergence (Issue #3124)

### 1. Bilingual Parity & Disposition Ledger (142L vs 227L)

This English document is the sole `Canonical / Normative` SSOT. The sibling `.zh-CN.md` file is a `Non-Canonical / Informative` Chinese translation alongside this root document (outside the `docs/{en,zh-CN}/` `bilingual_counterpart` mirror tree). Differences between the historical 142L English draft and 227L Chinese text are governed by the 3-state disposition ledger:

| Clause Group | Disposition | Convergence Rule |
| :--- | :--- | :--- |
| Replay cursor, epoch monotonicity, and `RESYNC_REQUIRED` semantics | `PROMOTE_TO_EN_SSOT` | Normative clauses promoted into this English SSOT |
| Legacy `eight-family` delivery/replay references | `RETIRE_AS_SUPERSEDED` | Retired in favor of 9-family causal partial order (`#3124`) |
| Explanatory Chinese examples & transition walkthroughs | `INFORMATIVE_ONLY` | Retained in `.zh-CN.md` mirror without creating normative divergence |

### 2. Cross-Layer SSOT & Consumer Replay Contract

- **Idempotency & Replay Boundary Ownership (`04-memory-compiler`, `#3119` & `08-bmcp-protocol`)**: Replay windows and `CURSOR_OUT_OF_RANGE` retention lower bounds align to `04` E-side boundaries; cross-owner B/E/H/I idempotency namespaces and key profiles remain CANDIDATE/OPEN pending B/H/I agreement while `08` retains H ownership of BMCP request identity.
- **Transport & Logical Addressing Boundary (`08-bmcp-protocol`, `#3122`)**: Future transport framing and logical addressing boundaries belong to `08`, while the `bmcp://` URI scheme syntax itself remains unresolved/unfrozen pending `#3122`.
- **Consumer Replay & Currentness Rules**:
  - `REPLAYING_FROM_CURSOR` self-closes replay batch ACKs and transitions directly to `ACTIVE_STREAM` upon catch-up; live `F5` deltas injected during replay are rejected (`CAUSAL_ORDER_VIOLATION`).
  - `CURSOR_OUT_OF_RANGE` transitions to `RESYNC_REQUIRED`.
  - `Auth-First` & `Mid-Stream Auth Loss`: `AUTH_FAILED -> CLOSED` executes before cursor/fence parsing with zero buffered emission.
  - **Active Authenticated Forget-Fence Crossing**: When an authenticated peer in an active consumption state (`ACTIVE_STREAM`, `AWAITING_ACK`, or `REPLAYING_FROM_CURSOR`) crosses a newly committed `ForgetFence` (`FORGET_FENCE_ADVANCE`), it MUST immediately transition to `RESYNC_REQUIRED`; the server MUST immediately invalidate the old cursor and reject further consumption until post-fence recovery completes.
  - `FORGET_FENCE_ADVANCE` in `RESYNC_REQUIRED` enforces bounded atomic retry (`resync_attempt + 1 <= MAX_RESYNC_RETRIES`, else `RESYNC_LIMIT_EXCEEDED -> CLOSED`).
  - Recovery edge `RESYNC_REQUIRED -> ACTIVE_STREAM` requires ACK of a clean post-fence `F4` snapshot at the latest `fence_epoch`.
<!-- END:ISSUE-3124-C2-DELIVERY-REPLAY -->

## Convergence Addendum — `SSOT-6` ForgetFence Currentness Carrier Binding (`#4464`)

- **Normative Carrier (`01-system-architecture/system-boundaries.md` §14.1):** The sole normative delivery/reconnect/Applied currentness carrier is `ForgetFenceCurrentnessCarrierV1` (`ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` inside a DSSE + RFC 8785 JCS signed envelope with `proof_schema_version = "aimba.forget.fence.proof.v1"`, `d_authority_id`, `fence_issued_at_utc` (RFC 3339 UTC), `proof_digest_sha256`, and `i_anchor_ref` referencing Owner I's durable anti-rollback anchor).
- **All 7 Deprecated Aliases:** Legacy field names (`forget_fence_namespace_ref`, `forget_fence_generation_high_water`, `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `fence_epoch`, `fence_watermark_seq`, `tombstone_set_digest`) are deprecated non-normative aliases mapped 1-to-1 to `ForgetFenceCurrentnessCarrierV1` and MUST NOT be emitted as competing wire schemas.
- **Normative `target_set_digest`:** Computed as lowercase 64-hex `SHA256(JCS(sorted_unique(canonical_target_refs)))`, where `canonical_target_refs` is the deduplicated list of canonical `TypedObjectRef` strings sorted lexicographically by UTF-8 code unit; `lineage_manifest_digest` MUST NOT substitute. Frontmatter `decision_status` / `approved_version` / `Not-Applicable-To-Current-Version` governance pins remain untouched pending formal Owner ratification.
