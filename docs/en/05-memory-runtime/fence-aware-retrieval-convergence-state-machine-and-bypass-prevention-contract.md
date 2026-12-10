---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
      last_verification_note: "Normative pure-architecture contract for Issue #3498 (SEC17-03 fence-aware retrieval convergence state machine, universal visibility predicate, and multi-channel bypass prevention); runtime implementation and Owner ratification are tracked separately."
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
    canonical_status: Candidate
    canonical_scope: "SEC17-03 fence-aware retrieval convergence state machine, universal visibility predicate, and multi-channel bypass prevention contract closing phase-3.8.1-r-1.2.17 promotion gate and forget-fence L498 (Issue #3498)"
    canonical_scope_id: "memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention"
    canonical_scope_keywords:
      - sec17-03
      - fence-aware-retrieval
      - convergence-state-machine
      - universal-visibility-predicate
      - multi-hop-graph-pivot
      - bypass-prevention
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md"
---

- Source: [Normative source specification](../../../05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md)
- Source revision: 58c9087a2b415e39baa830f349a217836b6d82dd

# SEC17-03 Fence-Aware Retrieval Convergence State Machine, Universal Visibility Predicate, and Multi-Channel Bypass Prevention Contract

- Version: 1.0.0-draft
- Status: **Draft / Normative architecture target**
- Canonical source: `05-memory-runtime/fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md`
- Issue / Wave: Issue `#3498` / Wave `SEC17` (2026-12-10)
- Target baseline: `release/2026-12-10`
- Owners: Primary `Owner F` (Memory Runtime); Co-review `Owner I` (Security/Auth), `Owner D` (Memory Brain), `Owner G` (Storage/Context)
- Anchored invariants: `I-12`, `I-13`, `I-20`, `I-22`, `I-23`, `I-24` (zero new invariant IDs introduced)

## 1. Purpose, Audit Anchors, and Zero-Overlap Boundary

### 1.1 Normative Scope and Red-Team Audit Anchors

This pure-architecture contract closes two open security and governance defects identified in red-team audit of the `release/2026-12-10` baseline:

1. `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` **L322 and L380**: remains `CANDIDATE, Not Owner-Approved` and mandates `MUST NOT be silently promoted`, but lacks a machine-verifiable convergence state machine, explicit promotion gate, and four-Owner joint sign-off exit criteria.
2. `03-memory-brain/forget-fence-operation-and-publication-gate.md` **L498**: records `Index rebuild / Adapter replay / Context consumers — Visibility predicate must prevent bypass; OPEN / F-G-H`, leaving four empirically verified bypass attack surfaces open:
   - **Stale-index ghost memories**: FTS or ANN retrieval channels lagging behind `ForgetFenceGeneration` return forgotten memories, violating `I-20`.
   - **Hybrid RAG multi-hop Retrieval Pivot**: authorized vector seeds traverse a fenced or unauthorized intermediate graph node during 2-hop expansion (`Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)`), amplifying cross-tenant and privacy leakage ([arXiv:2602.08668](https://arxiv.org/abs/2602.08668), [arXiv:2508.17222](https://arxiv.org/abs/2508.17222)).
   - **Index rebuild snapshot bypass**: rebuild or backfill workflows replay historical snapshots without enforcing live runtime fences and lineage checks.
   - **Adapter replay re-injection**: reconnecting or replaying historical activation context re-injects forgotten or permission-revoked memories into inference context, violating `I-12`, `I-13`, and `I-20`.

### 1.2 Zero-Overlap Boundary

This contract MUST NOT duplicate or redefine:
- `SR17-03` (Scoped ANN pre-filtering internals);
- `SR19-06` (FTS5 physical erasure mechanics);
- `SR18-02` (`IndexWatermark` storage schema);
- `SEC17-01` (publish-gate revocation freshness and commit linearization);
- `SEC17-04` (global forget inventory completeness and six-owner evidence).

This contract specifically governs the `Owner F` retrieval convergence state machine, the `CANDIDATE -> APPROVED` promotion gate for `phase-3.8.1-r-1.2.17`, and the unified fail-closed visibility predicate and bypass rejection contract across FTS/ANN, multi-hop graph expansion, index rebuild, and Adapter replay.

### 1.3 Cursor Namespace Isolation (Preserving `R-05-01` through `R-05-03`)

In strict continuity with `phase-3.8.1-r-1.2.17` (`R-05-01`..`R-05-03`), `Owner F` MUST consume `ForgetFenceGeneration` as an opaque `Owner D`-issued typed value bound to `(ForgetOperation, target_set_digest, namespace)` and `PermissionEpoch` as an `Owner I`-issued typed value. `Owner F` MUST NOT compare, coerce, merge, or infer ordering between `ForgetFenceGeneration`, `IndexWatermark`, `PermissionEpoch`, `ContextVersion`, `ProducerRegistrationHighWater`, or `CanonicalCommitCursor`.

## 2. External First-Hand Standards and Security Research Grounding

1. **PostgreSQL MVCC Snapshot Isolation** ([PostgreSQL MVCC Docs](https://www.postgresql.org/docs/current/mvcc-intro.html)): establishes snapshot visibility boundaries and why concurrent readers observe stale versions unless bound to an authoritative visibility horizon.
2. **Elasticsearch NRT Search, Delete-by-Query, and Index Operations** ([NRT Search](https://www.elastic.co/docs/manage-data/data-store/near-real-time-search), [Delete by Query](https://www.elastic.co/docs/api/elasticsearch/operation/operation-delete-by-query), [Index Operations](https://www.elastic.co/docs/manage-data/data-store/index-operations-reference)): documents near-real-time segment refresh lag and segment-rebuild windows as root causes of visibility drift.
3. **Google Zanzibar** ([USENIX ATC '19](https://www.usenix.org/conference/atc19/presentation/pang) / [PDF](https://www.usenix.org/system/files/atc19-pang.pdf)): introduces monotonic freshness tokens (Zookies) to prevent the "new enemy" problem of stale authorization reads after revocation.
4. **OWASP LLM08:2025 Vector and Embedding Weaknesses** ([OWASP GenAI LLM08:2025](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/)): specifies fine-grained access control and cross-tenant data leakage risks in vector databases and RAG pipelines.
5. **Policy-Aware Vector Search** (*SeQureDB '26 / SIGMOD '26*, [arXiv:2606.19803](https://arxiv.org/abs/2606.19803)): frames the vision and research agenda for fine-grained access control (FGAC) in vector databases and its security/performance trade-offs, motivating this contract's normative requirement to enforce authorization predicates prior to top-k truncation.
6. **Retrieval Pivot Attacks in Hybrid RAG** ([arXiv:2602.08668](https://arxiv.org/abs/2602.08668)): empirically proves that 2-hop graph expansion from authorized vector seeds amplifies cross-tenant leakage unless every traversed hop re-evaluates policy and fence predicates.
7. **Exposing Privacy Risks in Graph Retrieval-Augmented Generation** ([arXiv:2508.17222](https://arxiv.org/abs/2508.17222)): demonstrates amplified structural entity and relation extraction risks in Graph RAG pipelines.

## 3. `FenceAwareConvergenceStateMachine` Contract

### 3.1 Canonical States

Every retrieval channel (FTS, ANN, Graph, Rebuild-Reader, Adapter-Context) MUST be governed by `FenceAwareConvergenceStateMachine` with exactly four canonical states:

| State | Semantics | Read / Retrieval Posture |
|---|---|---|
| `CONVERGED_CURRENT` | Channel index state is provably caught up with `active_forget_fence_gen` and `current_permission_epoch` (`lag == 0`). | Serve candidates through `UniversalVisibilityPredicateContract` `V(...)` pre-truncation and assembly handoff re-check. |
| `CONVERGING_FENCE_FILTERED` | Channel index trails `active_forget_fence_gen` within bounded catch-up window (`max_fence_convergence_lag_ms` / `max_fence_gen_skew`, both `TO_VALIDATE`). | Serve ONLY with mandatory live `V(...)` overlay filtering before truncation and at assembly handoff; unverified candidates MUST fail closed. |
| `REBUILD_IN_PROGRESS_FENCED` | Index rebuild or backfill is actively replaying committed `PUBLISHED` records. | Every replayed record MUST pass live `V(...)` + `PublicationReceipt` validation prior to index commit and read exposure; unverified snapshots MUST NOT be exposed. |
| `STALE_FENCE_BLOCKED_FAIL_CLOSED` | Channel lag exceeds tolerance, authoritative `ForgetFenceGeneration` or `PermissionEpoch` is unavailable/ambiguous, or fence invariant breach is detected. | **Fail-closed hard block**: reject all retrieval reads with `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`; degraded pass-through is strictly PROHIBITED. |

### 3.2 Normative State Transition Matrix

| From State | To State | Trigger | Mandatory Guard |
|---|---|---|---|
| `CONVERGED_CURRENT` | `CONVERGING_FENCE_FILTERED` | New `ForgetFenceGeneration` or `PermissionEpoch` published | Lag remains within `max_fence_convergence_lag_ms` and `max_fence_gen_skew` (`TO_VALIDATE`); live `V(...)` overlay active |
| `CONVERGED_CURRENT` | `REBUILD_IN_PROGRESS_FENCED` | Authorized index rebuild or backfill initiated | Rebuild WorkItem registered; live `V(...)` filter bound to rebuild pipeline |
| `CONVERGED_CURRENT` | `STALE_FENCE_BLOCKED_FAIL_CLOSED` | Authoritative fence/epoch unreachable, malformed, or skew limit exceeded | Immediate fail-closed block; emit sanitized telemetry |
| `CONVERGING_FENCE_FILTERED` | `CONVERGED_CURRENT` | Channel catches up to `active_forget_fence_gen` | Monotonic convergence proof verified against `Owner D` fence snapshot |
| `CONVERGING_FENCE_FILTERED` | `STALE_FENCE_BLOCKED_FAIL_CLOSED` | Lag exceeds `max_fence_convergence_lag_ms` or `max_fence_gen_skew`, or fence authority lost | Immediate fail-closed block; reject degraded pass-through |
| `REBUILD_IN_PROGRESS_FENCED` | `CONVERGED_CURRENT` | Rebuild completes and parity check passes | Zero forgotten items in rebuilt index (`forgotten_item_leakage_rate == 0.0`) and current fence proof verified |
| `REBUILD_IN_PROGRESS_FENCED` | `STALE_FENCE_BLOCKED_FAIL_CLOSED` | Rebuild exceeds `max_rebuild_fenced_window_s` (`TO_VALIDATE`), fails verification, or loses fence authority | Immediate fail-closed block; quarantine unverified segments |
| `STALE_FENCE_BLOCKED_FAIL_CLOSED` | `CONVERGING_FENCE_FILTERED` | Authoritative fence/epoch restored and catch-up started | Fresh `Owner D` fence + `Owner I` epoch bindings verified; live `V(...)` overlay active |
| `STALE_FENCE_BLOCKED_FAIL_CLOSED` | `REBUILD_IN_PROGRESS_FENCED` | Full fenced rebuild initiated after stale block | Registered rebuild WorkItem with mandatory live `V(...)` filter |
| **`STALE_FENCE_BLOCKED_FAIL_CLOSED`** | **`CONVERGED_CURRENT`** | **FORBIDDEN DIRECT TRANSITION** | **MUST BE REJECTED 100% FAIL-CLOSED**; recovery MUST pass through `CONVERGING_FENCE_FILTERED` or `REBUILD_IN_PROGRESS_FENCED` with verified convergence proof |

### 3.3 Machine-Verifiable `CANDIDATE -> APPROVED` Promotion Gate (`phase-3.8.1-r-1.2.17` L322/L380)

To close `phase-3.8.1-r-1.2.17` L322 and L380, any promotion from `CANDIDATE` to `APPROVED` MUST satisfy the following fail-closed schema:

```yaml
promotion_gate:
  target_artifact: "05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md"
  target_commit_sha: "<string: ^[0-9a-f]{40}$>"
  target_artifact_blob_sha256: "<string: ^[0-9a-f]{64}$>"
  silent_promotion_prohibited: true
  required_owners: ["Owner F", "Owner I", "Owner D", "Owner G"]
  same_commit_sha_required: true
  required_gates:
    - "GATE-SEC17-03-01"
    - "GATE-SEC17-03-02"
    - "GATE-SEC17-03-03"
    - "GATE-SEC17-03-04"
    - "GATE-SEC17-03-05"
    - "GATE-SEC17-03-06"
  trust_anchor_ref: "<immutable-uri-pinned-at-target_commit_sha-or-root-sha256>"
  attestation_envelope:
    payload_type: "application/vnd.amba.sec17-03.owner-promotion-attestation.v1+json"
    canonicalization: "RFC 8785 (JCS)"
    signed_payload_fields:
      - "target_artifact"
      - "target_commit_sha"
      - "target_artifact_blob_sha256"
      - "owner_role"
      - "principal_id"
      - "role_binding_authority"
      - "role_binding_digest_sha256"
      - "signed_commit_sha"
      - "decision"
      - "signed_at_utc"
      - "verification_method"
      - "gate_evidence_bundle_sha256"
  owner_attestations: # array<object>, minItems: 4, maxItems: 4, uniqueKey: owner_role
    - owner_role: { enum: ["Owner F", "Owner I", "Owner D", "Owner G"] }
      principal_id: "<string: authoritative-principal-id>"
      role_binding_authority: "<string: Owner-I-or-governance-role-registry-uri>"
      role_binding_digest_sha256: "<string: ^[0-9a-f]{64}$>"
      signed_commit_sha: "<string: ^[0-9a-f]{40}$>"
      decision: { enum: ["APPROVE", "REJECT"] }
      signed_at_utc: "<string: RFC-3339-UTC>"
      gate_evidence_bundle_sha256: "<string: ^[0-9a-f]{64}$>"
      payload_sha256: "<string: ^[0-9a-f]{64}$>" # SHA-256 of JCS(signed_payload_fields)
      verification_method: { enum: ["signed_git_attestation", "verified_provenance_receipt"] }
      signer_identity_ref: "<string: key_id_fingerprint OR canonical_oidc(issuer,subject,audience)>"
      signature_or_receipt_ref: "<string: immutable-dsse-or-receipt-uri>"
      signature_sha256: "<string: ^[0-9a-f]{64}$>"
  gate_evidence_records: # array<object>, minItems: 6, maxItems: 6, uniqueKey: gate_id
    - gate_id: { enum: ["GATE-SEC17-03-01", "GATE-SEC17-03-02", "GATE-SEC17-03-03", "GATE-SEC17-03-04", "GATE-SEC17-03-05", "GATE-SEC17-03-06"] }
      evaluated_commit_sha: "<string: ^[0-9a-f]{40}$>"
      verdict: { enum: ["PASS", "FAIL"] }
      evidence_ref: "<string: immutable-ci-or-conformance-artifact-uri>"
      evidence_sha256: "<string: ^[0-9a-f]{64}$>"
  missing_or_mismatched_sha_action: "FAIL_CLOSED_REJECT"
```

**Mandatory Machine Verification Rules (Fail-Closed):**
1. **Closed Schema & Uniqueness**: Verify `silent_promotion_prohibited == true`, `target_commit_sha` matches `^[0-9a-f]{40}$` and resolves to the candidate revision of `target_artifact` with digest `target_artifact_blob_sha256`; verify `owner_attestations` has exactly 4 records with unique `owner_role` values forming a bijection with `required_owners`, and `gate_evidence_records` has exactly 6 records with unique `gate_id` values forming a bijection with `required_gates`.
2. **Gate Evidence Integrity & Bundle Digest**: Verify every `gate_evidence_records[j]` has `evaluated_commit_sha == target_commit_sha`, `verdict == "PASS"`, and a resolvable immutable `evidence_ref` matching `evidence_sha256`; compute `gate_evidence_bundle_sha256` as SHA-256 over the RFC 8785 (JCS) serialization of `gate_evidence_records` sorted by `gate_id`.
3. **Trust Anchor, Unique Signer Identity & Method Binding**: Resolve `trust_anchor_ref` (pinned at `target_commit_sha` or an immutable governance root hash) and `role_binding_authority` (verifying `role_binding_digest_sha256`) to confirm `(owner_role, principal_id)` resolves to **exactly one** active authorized signing identity and its allowed `verification_method` (`signed_git_attestation` -> exact signing key ID/fingerprint; `verified_provenance_receipt` -> exact OIDC `(issuer, subject, audience)` tuple). Any unresolvable, revoked, method-mismatched, or multi-mapped binding MUST `FAIL_CLOSED_REJECT`.
4. **Canonical Payload Reconstruction**: For each of the 4 `owner_attestations`, verify `signed_commit_sha == target_commit_sha`, `decision == "APPROVE"`, and `gate_evidence_bundle_sha256` equals the digest computed in Step 2; reconstruct the exact 12-field `signed_payload_fields` object (including `verification_method`) in RFC 8785 (JCS) canonical form and verify its SHA-256 equals `payload_sha256`.
5. **Cryptographic Signature & Strict Signer-Identity Equivalence**: Verify `signature_or_receipt_ref` (digest matching `signature_sha256`) cryptographically against `trust_anchor_ref` under `verification_method` and `payload_type` over the exact `payload_sha256` subject digest, AND extract the actual verified signer identity from the signature/receipt (`key_id` for `signed_git_attestation`, or verified OIDC `(issuer, subject, audience)` for `verified_provenance_receipt`). The verifier MUST enforce exact field-by-field equality `actual_verified_signer == signer_identity_ref == resolved_step3_identity_for(owner_role, principal_id)`. Signatures by any other trusted principal, signatures with mismatched `verification_method`, or signatures covering only a raw commit SHA or partial field subset MUST be rejected.
6. **Fail-Closed Rejection**: If any check in Steps 1–5 fails (missing, duplicate, unauthorized, multi-mapped, signer-identity mismatch, method mismatch, tampered, unverified, non-`APPROVE`, non-`PASS`, or mismatched SHA/digest), promotion MUST return `FAIL_CLOSED_REJECT` and status MUST remain `CANDIDATE`.

## 4. `UniversalVisibilityPredicateContract`

### 4.1 Fail-Closed Conjunctive Predicate Definition

Every retrieval, expansion, rebuild, and replay path MUST evaluate the single authoritative fail-closed conjunctive predicate:

```text
V(item, active_forget_fence_gen, current_permission_epoch, scope_acl) -> ALLOW | DENY(reason_code)
```

`V(...)` returns `ALLOW` if and only if **all four** conjuncts evaluate to `TRUE` from authoritative sources (any `FALSE`, `UNKNOWN`, `STALE`, or missing metadata MUST yield `DENY`):

1. **Direct tombstone absence (`I-20`)**: `item.memory_id` is NOT covered by any active `Owner D` Forget tombstone or target-set digest at or below `active_forget_fence_gen`.
2. **Transitive lineage tombstone absence (`I-20`)**: for every ancestor `p` in the transitive closure of `item.lineage_parent_ids`, `p` is NOT covered by any active `Owner D` Forget tombstone at or below `active_forget_fence_gen`. Missing or truncated `lineage_parent_ids` MUST fail closed.
3. **Fresh authorization at monotonic epoch (`I-13`)**: `Owner I` evaluates `scope_acl` for `(principal, tenant, scope, item)` with decision freshness `decision_epoch >= current_permission_epoch` (Zanzibar Zookie monotonic freshness semantics). Cached decisions with `decision_epoch < current_permission_epoch` MUST be rejected.
4. **Untrusted data isolation boundary (`I-12`)**: `item` carries a verified provenance and trust-isolation marker permitting entry into the target retrieval/inference context; untrusted, quarantined, or unverified external/replayed payloads MUST NOT cross into authoritative context.

### 4.2 Mandatory Four-Channel Exception-Free Coverage

| Channel / Path | Mandatory Enforcement Point | Required Behavior on Violation |
|---|---|---|
| **1. FTS / ANN Retrieval** | (a) **Pre-truncation filtering**: as a normative security requirement of this contract (informed by FGAC trade-offs in [arXiv:2606.19803](https://arxiv.org/abs/2606.19803)), `V(...)` MUST filter candidates BEFORE `top-k` ranking/truncation to prevent recall starvation and unauthorized leakage; (b) **Assembly handoff re-check**: re-verify `V(...)` against latest `active_forget_fence_gen` and `current_permission_epoch` immediately before context assembly. | Exclude item; if index trails beyond tolerance, block channel with `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`. |
| **2. Multi-Hop Graph Expansion** | **Per-hop pruning**: `V(...)` MUST be evaluated at every hop `h >= 1` on both the candidate intermediate node and traversed edge BEFORE expanding neighbors at hop `h + 1`. Traversing through a fenced or unauthorized intermediate node (`Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)`) is strictly PROHIBITED. | Prune branch immediately at `Mid`; never enqueue `Mid`'s neighbors; emit/record `ERR_FENCED_HOP_TRAVERSAL_BLOCKED`. |
| **3. Index Rebuild / Backfill Catch-Up** | During `REBUILD_IN_PROGRESS_FENCED`, only committed `PUBLISHED` records with valid `PublicationReceipt` are eligible; every replayed record and its `lineage_parent_ids` MUST pass live `V(...)` before index commit and before any read exposure. | Quarantine/exclude covered or unknown records; enforce `forgotten_item_leakage_rate == 0.0`; emit `ERR_REPLAY_FENCE_VIOLATION` on stale replay injection. |
| **4. Adapter Replay / Context Consumers** | Every replayed historical activation context or queued Adapter delivery MUST be re-validated against live `V(...)`, current `active_forget_fence_gen`, and `current_permission_epoch` before inference-context handoff. Prior acceptance of a queued delivery MUST NOT authorize exposure. | Reject or suppress stale delivery; trigger rebuild from current authorized Context; emit `ERR_REPLAY_FENCE_VIOLATION`. |

## 5. `BypassRejectionAndTelemetryContract`

### 5.1 Canonical Error Codes

| Error Code | Trigger Condition | Mandatory Runtime Action |
|---|---|---|
| `ERR_STALE_INDEX_BEHIND_FORGET_FENCE` | FTS/ANN/Graph index watermark trails `active_forget_fence_gen` beyond tolerance or fence authority is unavailable | Transition to `STALE_FENCE_BLOCKED_FAIL_CLOSED`; reject read; zero degraded pass-through |
| `ERR_FENCED_HOP_TRAVERSAL_BLOCKED` | Multi-hop graph expansion encounters a fenced, forgotten, or unauthorized intermediate node/edge | Prune hop branch immediately; block traversal to downstream authorized targets; record sanitized hop-block telemetry |
| `ERR_REPLAY_FENCE_VIOLATION` | Index rebuild or Adapter replay attempts to inject/expose an item whose direct ID or `lineage_parent_ids` is fenced or whose `PermissionEpoch` is revoked | Reject/suppress payload; preserve `forgotten_item_leakage_rate == 0.0`; emit sanitized replay-violation telemetry |

### 5.2 Telemetry Redaction and `I-22` Operational Threshold Classification

1. **Zero-plaintext telemetry redaction**: all rejection logs, metrics, and audit records MUST contain ZERO raw memory content/body, ZERO embedding vector floats, and ZERO deleted/forgotten item titles or entity names. Permitted fields are strictly limited to opaque IDs/digests, canonical error code, `ForgetFenceGeneration`, `PermissionEpoch`, channel ID, hop depth, and aggregate counters.
2. **Hard security invariant (`I-20`)**:
   - `forgotten_item_leakage_rate == 0.0` (non-negotiable hard invariant across all four channels).
3. **Operational lag and latency thresholds (`I-22` — `TO_VALIDATE`)**:
   - `max_fence_convergence_lag_ms`: `TO_VALIDATE`
   - `max_fence_gen_skew`: `TO_VALIDATE`
   - `max_rebuild_fenced_window_s`: `TO_VALIDATE`
   - `max_visibility_predicate_p99_ms`: `TO_VALIDATE`

No numeric SLA value may be promoted out of `TO_VALIDATE` without empirical benchmark evidence per `I-22`.

## 6. Six Falsifiable Red-Team CI / Conformance Gates (`GATE-SEC17-03-01`..`06`)

| Gate ID | Red-Team Test Scenario | Falsifiable Pass Criterion |
|---|---|---|
| `GATE-SEC17-03-01` | Attempt direct transition `STALE_FENCE_BLOCKED_FAIL_CLOSED -> CONVERGED_CURRENT`, or promote `phase-3.8.1-r-1.2.17` to `APPROVED` without 4-Owner (`F/I/D/G`) same-SHA joint sign-off and `GATE-SEC17-03-01..06` evidence. | 100% fail-closed rejection; state remains blocked and artifact remains `CANDIDATE`. |
| `GATE-SEC17-03-02` | Force FTS/ANN index lag behind `active_forget_fence_gen` past tolerance window and issue retrieval queries. | Zero degraded pass-through; 100% rejection returning `ERR_STALE_INDEX_BEHIND_FORGET_FENCE`. |
| `GATE-SEC17-03-03` | Construct 2-hop Hybrid RAG graph `Seed(authorized) -> Mid(forgotten/fenced) -> Target(authorized)` and execute vector-seeded graph expansion. | Per-hop pruning blocks traversal at `Mid` 100% of the time; `Target` is unreachable via `Mid`; `ERR_FENCED_HOP_TRAVERSAL_BLOCKED` is emitted/recorded. |
| `GATE-SEC17-03-04` | Inject items with forgotten `lineage_parent_ids` during `REBUILD_IN_PROGRESS_FENCED` and within historical Adapter Replay payloads. | `forgotten_item_leakage_rate == 0.0`; 100% interception triggering `ERR_REPLAY_FENCE_VIOLATION`. |
| `GATE-SEC17-03-05` | Audit all rejection/interception logs, traces, and metrics produced across `GATE-SEC17-03-01..04`. | Zero raw memory text, zero embedding vector values, and zero deleted/forgotten titles appear in any telemetry sink. |
| `GATE-SEC17-03-06` | Run pure-architecture and bilingual parity checks (`I-22`/`I-23`/`I-24`). | All four lag/latency parameters marked `TO_VALIDATE`; zero `crates/**` edits; canonical doc and `docs/{en,zh-CN}/` mirrors are 1-to-1 aligned with exact `Source revision` blob SHA. |

## 7. Stage 2 Minimal Backlink Plan and Explicit Non-Claims (`I-23`/`I-24`)

### 7.1 Stage 2 Minimal Backlink Targets (Zero-Conflict Deferral)

To preserve zero-conflict parallel delivery on `release/2026-12-10` across Wave `SEC17`, this Stage 1 PR introduces standalone contract files only. Stage 2 post-integration backlinks MUST wire:
- `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` **L322 and L380** -> link to Section 3.3 promotion gate of this contract;
- `03-memory-brain/forget-fence-operation-and-publication-gate.md` **L498** (and its split `docs/{en,zh-CN}/` mirror files) -> link to Sections 4–6 of this contract for `Index rebuild / Adapter replay / Context consumers`.

### 7.2 Explicit Non-Claims (`I-23`, `I-24`)

This document is a pure-architecture normative specification (`decision_status: Draft`, `canonical_status: Candidate`). It does **not** claim:
- Rust runtime implementation in `crates/**`;
- execution or passing results of runtime fault-injection tests for `GATE-SEC17-03-01..06`;
- 4-Owner (`Owner F`, `Owner I`, `Owner D`, `Owner G`) ratification or promotion of `phase-3.8.1-r-1.2.17` to `APPROVED`;
- closure of `CR-P1-01` or any benchmark validation of `TO_VALIDATE` thresholds.
