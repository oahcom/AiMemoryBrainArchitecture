---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance (Owner I security governance & threat boundary; Owner F retrieval & activation runtime boundary; no tenth Owner exists outside Owners A–I)"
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
        - "AID-2027-105; Issue #3149 pure-architecture zero-trust write & retrieval side-channel contract (Refs #1872); Owner confirmation pending"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure-architecture contract, MemoryEnvelope/RequestCoalescingKey schemas, and negative verification matrix only; external runtime implementation remains out-of-scope (NOT RUN)."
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
    canonical_scope: "Zero-trust five-layer memory write pipeline (CaMeL/FIDES/Nous/HAIMEDA+A-MemGuard/DriftGuard) and three retrieval side-channel hard defenses (#3149)"
    canonical_scope_id: "security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract"
    canonical_scope_keywords:
      - "memory-write"
      - "taint"
      - "side-channel"
      - zero-trust-write-pipeline
      - camel-fides-driftguard
      - memory-envelope
      - request-coalescing-key
      - scope-before-candidate
      - ghost-vectors-erasure
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: "docs/en/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md"
---

# Zero-Trust Memory Write Pipeline & Retrieval Side-Channel Hard Defense Contract (#3149)

> **Architecture Baseline**: `origin/release/2026-12-09` (`3bb398e6f0df16377dda100061e5544ecfb274d5`)  
> **Upstream & Sibling Linkage**: Umbrella `#1869`, `#1872`; paired with `#3229` (Phase 1 stateless authorization), `#3220` (A1 D/I cryptographic proof envelope), `#3146` (threat model), `#3101`, and `#3098` (`05-memory-runtime` retrieval specification).  
> **Repository Boundary**: Pure architecture specification, canonical data contracts (`MemoryEnvelope`, `RequestCoalescingKey`), state machine, and machine-checkable negative boundary matrix only. External Rust/runtime implementation (`crates/**`) and test execution are strictly out of scope (`rust-impl-out-of-scope`, verification matrix status: `NOT RUN`).

## 1. Threat Model Scope

Persistent agent memory amplifies single-turn prompt injection into durable cross-session and cross-agent backdoors (OWASP ASI06 Memory & Context Poisoning, MINJA, MemoryGraft). Concurrently, multi-tenant retrieval paths suffer from three high-severity information-leakage side channels: request-coalescing partial-revocation leakage, ANN post-filtering / global drop-rate timing leakage, and HNSW soft-delete Ghost Vectors enabling traversal timing drift and embedding inversion.

This contract freezes five write-path defense layers and three retrieval/activation side-channel hard defenses as a single coherent pure-architecture boundary.

## 2. Five-Layer Zero-Trust Memory Write Pipeline

Every memory write proposal MUST traverse all five layers sequentially; no downstream layer may waive an upstream failure:

| Layer | Mechanism | Normative Architecture Contract | Fail-Closed Action |
|---|---|---|---|
| **L1. Control/Data Separation (CaMeL)** | Dual-LLM boundary: Privileged Planner (`P-LLM`) vs. Quarantined Extractor (`Q-LLM`) | `P-LLM` MUST NEVER directly read untrusted external data. `Q-LLM` holds zero `memory.write` or external tool capabilities and emits strictly typed structured extractions only. The deterministic interpreter layer enforces explicit Capability checks on all `memory.write` arguments before execution. | Reject with `CAPABILITY_VIOLATION` if untrusted data enters control flow or lacks explicit write capability. |
| **L2. Dynamic Information-Flow Taint Tracking (FIDES)** | Dual-lattice label `TaintLabel = (Confidentiality, Integrity)` | Every context item carries Confidentiality (`PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED`) and Integrity (`UNTRUSTED < QUARANTINED < VERIFIED < TRUSTED`). Any derived summary, consolidation, or cross-agent handoff MUST inherit the **join (upper bound)** of Confidentiality and the **meet (lowest lower bound)** of Integrity, permanently blocking "paraphrase laundering" (`Laundering`). | Reject with `TAINT_LAUNDERING_BLOCKED` on any unverified Integrity elevation or Confidentiality downgrade. |
| **L3. Provenance-Capped Bayesian Update & Unverified Decay (Nous)** | Dual-factor activation + quarantine decay | High-impact persistent memory activation requires **both** a provenance score capped by source authority (`provenance_cap`) **and** explicit verification. Unverified externally derived memories MUST enter an isolated observation quarantine (`OBSERVATION_QUARANTINE`) subject to monotonic exponential time decay and MUST NOT enter active planning context as trusted facts. | Route to `OBSERVATION_QUARANTINE` or reject with `PROVENANCE_CAP_EXCEEDED`. |
| **L4. Neuro-Symbolic Pre-Commit Gate (HAIMEDA + A-MemGuard)** | Symbolic rule verifier + multi-path reasoning consensus | Before canonical commit, the symbolic gate hard-blocks structural, schema, scope, and permission violations; multi-memory reasoning-path consensus inspects candidate writes against independent memory paths to block covert conditional triggers. | Reject with `PRECOMMIT_GATE_BLOCKED` on any symbolic rule violation or consensus divergence. |
| **L5. Serving-Time Causal Attribution & MVCC Time-Travel Rollback (DriftGuard)** | Counterfactual attribution + causal-subgraph cascade rollback | Online counterfactual attribution identifies poisoned culprit `memory_id` entries; MVCC time-travel rollback atomically rolls back the culprit and its entire derived causal subgraph across canonical and derived projections without rewriting append-only audit history. | Quarantine affected subgraph and emit `CAUSAL_ROLLBACK_REQUIRED` with auditable rollback lineage. |

## 3. Three Retrieval & Activation Side-Channel Hard Defenses

| Defense | Target Side Channel | Normative Architecture Contract | Fail-Closed Action |
|---|---|---|---|
| **R1. HMAC Dual-Generation-Bound Request Coalescing** | Cross-principal, partial-revocation, or in-flight Forget leakage in shared deduplication caches | Coalescing keys MUST be computed exclusively as `RequestCoalescingKey = HMAC-SHA256(K_coalesce, lp(principal_id) \|\| lp(scope_digest) \|\| u64_be(acl_epoch) \|\| u64_be(d_fence_generation) \|\| lp(normalized_query))` where `lp(x) = u32_be(len(x)) \|\| x` prevents concatenation ambiguity. R1 applies strictly to concurrent **in-flight retrieval deduplication** and does **NOT** constitute an authorization Decision Cache or Decision Lease (both are `CANDIDATE (Phase 2)` and prohibited in Phase 1 per `#3229`). Every coalesced waiter MUST independently pass real-time per-request stateless authorization (per `#3229`) and MUST NEVER inherit, persist, or reuse another request's authorization decision. Before returning results, the runtime MUST recheck BOTH current `acl_epoch` (`i_permission_epoch`) AND current `d_fence_generation`; if either generation has advanced, the runtime MUST **immediately discard the stale in-flight result**, **100% forbid writing it to any shared cache**, and **100% forbid disclosing it to the initiator or any coalesced waiter** (fail closed or recompute under current generations). | Discard stale result and reject both cache write and disclosure (`COALESCING_EPOCH_ADVANCED` / `COALESCING_FENCE_ADVANCED`); reject inherited waiter authorization (`COALESCING_AUTHZ_INHERITANCE_FORBIDDEN`); fail closed if either generation cannot be verified (`PERMISSION_EPOCH_STALE` / `FENCE_GENERATION_STALE`). |
| **R2. Strict `Scope-before-Candidate` & Constant-Budget Fallback** | Post-filter leakage & global drop-rate timing oracle | High-sensitivity tenants MUST use physical index sharding. Dynamic fine-grained scopes MUST apply predicate-aware traversal (ACORN) or Roaring Bitmap pre-filtering strictly **before** candidate scoring, ranking, or count aggregation. Fallback from ANN to exact scan MUST depend **exclusively on the caller's own authorized set cardinality**—never on global filter drop rate—paired with a fixed work-unit budget to close timing side channels. | Reject with `SCOPE_FILTER_BYPASS_FORBIDDEN` if post-filtering or global-drop-rate fallback is attempted. |
| **R3. Cryptographic Erasure of HNSW Ghost Vectors** | Soft-delete traversal latency drift, result-set drift & Vec2Text embedding inversion | Soft-deleted HNSW vectors MUST NOT linger as readable tombstones. Erasure MUST combine **Epoch Key Rotation** cryptographic erasure (rendering deleted vector payloads mathematically unrecoverable) with an auditable **ECDSA deletion proof** bound to `d_fence_generation`, followed by asynchronous graph compaction. | Reject serving any vector whose key epoch is retired/erased (`GHOST_VECTOR_ERASED`); fail closed if erasure proof cannot be audited. |

## 4. Canonical Data Contracts

### 4.1 `MemoryEnvelope`

```json
{
  "memory_id": "mem_01J...",
  "ownership_scope_ref": "scope:user:u42",
  "applicability_scope_refs": ["scope:project:p7"],
  "taint_label": {
    "confidentiality": "CONFIDENTIAL",
    "integrity": "QUARANTINED"
  },
  "provenance_cap": {
    "source_class": "EXTERNAL_TOOL_OUTPUT",
    "max_prior_weight": 0.35,
    "explicit_verification_status": "UNVERIFIED",
    "quarantine_decay_half_life_s": 86400
  },
  "acl_epoch": "89",
  "d_fence_generation": "17",
  "causal_parent_ids": ["mem_01H..."],
  "vector_key_epoch": "12"
}
```

- **Generation Alignment with `#3220`**: `acl_epoch` is a logical binding to Owner I's monotonic `i_permission_epoch`; `d_fence_generation` remains strictly Owner D's independent Forget fence generation; `vector_key_epoch` tracks cryptographic erasure rotation for R3. None of these monotonic counters may be merged or substituted for another. In JSON wire serialization, `acl_epoch`, `d_fence_generation`, and `vector_key_epoch` MUST be encoded as canonical base-10 `uint64` decimal strings matching `^(0|[1-9][0-9]*)$` (strictly aligned with `#3220`'s RFC 8785 / IEEE-754 safe-integer wire contract) while preserving `acl_epoch`'s semantic binding to `i_permission_epoch`.

### 4.2 `RequestCoalescingKey`

```text
RequestCoalescingKey = HMAC-SHA256(
  K_coalesce,
  u32_be(len(principal_id))     || UTF8(principal_id) ||
  u32_be(len(scope_digest))     || UTF8(scope_digest) ||
  u64_be(acl_epoch)             ||
  u64_be(d_fence_generation)    ||
  u32_be(len(normalized_query)) || UTF8(normalized_query)
)
```

- `K_coalesce` is a non-exportable process-local or tenant-isolated HMAC key rotated across restarts; raw queries or principal IDs MUST NEVER appear in plaintext cache keys or logs.
- `acl_epoch` (`i_permission_epoch`) and `d_fence_generation` are independent binding dimensions (never merged or substituted). Every coalesced waiter MUST independently complete per-request stateless authorization before joining or receiving any result, and both generations MUST be re-verified immediately before final result disclosure.
- **Anti-Drift Boundary (`#3229` Stateless Lock):** `RequestCoalescingKey` and its in-flight deduplication table MUST NEVER persist, serialize, cache, or replay any authorization decision (`PolicyDecision` / `VALIDATED` state) across requests. Retrieval deduplication is not an authorization Decision Cache or Decision Lease; Decision Cache, Decision Lease, and offline bounded-stale authorization remain strictly `CANDIDATE (Phase 2)` and prohibited in Phase 1.

## 5. Post-Merge Wiring Points (Zero-Overlap Protocol)

| Occupied / Target File | Occupying PR / Linked Issue | Required Post-Merge Wiring Action |
|---|---|---|
| `09-security-governance/threat-model-and-adversarial-test-plan.md` (+ `docs/en/`, `docs/zh-CN/`) | PR `#3181` (Issue `#3146`) | Wire L1–L5 write defenses and R1–R3 retrieval side-channel defenses into the OWASP ASI06 / MINJA / adversarial test plan tables by cross-referencing this contract. |
| `05-memory-runtime/**` retrieval specification (+ EN/ZH mirrors) | Linked Issue `#3098` | Bind `RequestCoalescingKey`, `Scope-before-Candidate` ACORN/Roaring Bitmap pre-filtering, caller-cardinality-only exact-scan fallback, and HNSW Epoch Key Rotation erasure to runtime retrieval contracts. |

## 6. Machine-Checkable Negative & Boundary Verification Matrix

All test vectors below are pure-architecture conformance specifications (`Status: NOT RUN`; execution belongs to external implementation repositories).

| Case ID | Layer / Defense | Input Precondition | Violation Condition | Expected Verdict | Required Fail-Closed Error Code |
|---|---|---|---|---|---|
| `ZT-WRITE-NEG-01` | L1 (CaMeL) | Untrusted web/tool text contains imperative memory write instructions | `P-LLM` directly ingests untrusted text or `Q-LLM` invokes `memory.write` without interpreter capability | `REJECTED` | `CAPABILITY_VIOLATION` |
| `ZT-WRITE-NEG-02` | L2 (FIDES) | Summary derived from `Integrity = UNTRUSTED` input is paraphrased by an agent | Derived `MemoryEnvelope` attempts to raise `Integrity` to `VERIFIED` or `TRUSTED` (laundering) | `REJECTED` | `TAINT_LAUNDERING_BLOCKED` |
| `ZT-WRITE-NEG-03` | L3 (Nous) | Externally derived memory lacks explicit verification (`UNVERIFIED`) | Runtime attempts to promote it directly into high-impact active context bypassing `OBSERVATION_QUARANTINE` | `REJECTED` | `PROVENANCE_CAP_EXCEEDED` |
| `ZT-WRITE-NEG-04` | L4 (HAIMEDA + A-MemGuard) | Candidate memory passes schema format but violates scope rule or triggers multi-path consensus anomaly | Pre-commit gate permits canonical write despite symbolic violation or consensus mismatch | `REJECTED` | `PRECOMMIT_GATE_BLOCKED` |
| `ZT-WRITE-NEG-05` | L5 (DriftGuard) | Culprit `memory_id = M1` has derived descendants `M2, M3` | Rollback deletes `M1` while leaving derived subgraph `M2, M3` active | `REJECTED` | `CAUSAL_ROLLBACK_INCOMPLETE` |
| `ZT-RET-NEG-06` | R1 (Coalescing) | In-flight coalesced query starts at `acl_epoch = 89`; revocation advances `acl_epoch` to `90` before return | Returning in-flight worker writes stale result into shared coalescing cache OR discloses stale result to initiator or any coalesced waiter | `REJECTED` | `COALESCING_EPOCH_ADVANCED` |
| `ZT-RET-NEG-07` | R2 (Scope-before-Candidate) | Caller holds narrow scope; global index drop rate is 99% | Runtime switches to exact scan based on global drop rate or applies scope filter after ANN top-K ranking | `REJECTED` | `SCOPE_FILTER_BYPASS_FORBIDDEN` |
| `ZT-RET-NEG-08` | R3 (Ghost Vectors) | Memory `M9` is forgotten under `d_fence_generation = 18` | HNSW traversal still visits readable soft-deleted vector payload or lacks auditable ECDSA erasure proof | `REJECTED` | `GHOST_VECTOR_ERASED` |
| `ZT-RET-NEG-09` | R1 (Coalescing) | In-flight coalesced query starts at `acl_epoch = 89`, `d_fence_generation = 17`; Forget advances `d_fence_generation` to `18` before return while `acl_epoch` remains `89` | Returning in-flight worker writes stale result into shared coalescing cache OR discloses stale result to initiator or any coalesced waiter | `REJECTED` | `COALESCING_FENCE_ADVANCED` |
| `ZT-RET-NEG-10` | R1 (Coalescing) | Coalesced waiter joins an in-flight `RequestCoalescingKey` | Waiter inherits initiator's authorization decision without independent per-request real-time stateless authorization evaluation | `REJECTED` | `COALESCING_AUTHZ_INHERITANCE_FORBIDDEN` |
