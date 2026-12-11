---
document_metadata:
  domain: memory-context
  role: normative-standard
  steward: "Owner G (Primary, Memory Context); Owner F/D/I (Cross-Domain Co-Review)"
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
        - "14-ai-development/work-items/AID-2027-1078/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture contract for Issue #1146; Owner G/F/D/I adjudication and Stage 2 implementation (#1144) pending."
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
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  bilingual_counterpart:
    source: "06-memory-context/context-version-parent-identity-and-lineage-contract.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-version-parent-identity-and-lineage-contract.md"
---

# ContextVersion Parent Identity and Lineage Validation Contract

> Source: `06-memory-context/context-version-parent-identity-and-lineage-contract.md` · Source revision: `3dad322763a9b3cc16dfb54394532f4a20d41f10`

- **Issue**: `#1146` (`[MEMORY CONTEXT] Validate that a ContextVersion parent belongs to the same Context`; batch frame `#1099`; umbrella `#1870`).
- **Status**: **CANDIDATE (Stage 1 Pure-Architecture Contract)** — Normative domain specification for Memory Context parent-version binding; does not authorize Stage 2 implementation, schema/DDL changes, or `crates/**` edits.
- **Owners**: Owner G (Primary — `ContextVersion`, `ContextHead`, `ContextChangeSet` domain contract); Owner F / Storage (Co-Review — authoritative durable `ContextVersion` store, CAS, crash recovery, and replay); Owner D (Canonical revision & Forget currentness); Owner I (Authorization & Scope authority).
- **Baseline Anchors**: `06-memory-context/context-version-contract-convergence.md`, `06-memory-context/context-version-immutability-decision.md`, `06-memory-context/context-versioning.md`, related issues `#1144` (durable `ContextVersion` history and authoritative head), `#1143` (Context-scoped idempotency replay), and `#1119` (same-Claim parent validation on `ClaimRevision` acceptance).

## 1. Scope, Problem Statement, and Authority Boundaries

### 1.1 Defect Addressed

Comparing only caller-supplied `ContextHead.context_id == ContextChangeSet.context_id` and `ContextHead.version == ContextChangeSet.base_version` is **insufficient** to prove parent lineage integrity. Because `ContextHead` is caller-constructible and carries only `(context_id, version, sequence)`, a caller can fabricate a `ContextHead` claiming `context_id = B` with `version = Some(V-A1)` where `V-A1` actually belongs to Context `A`, submit a `ContextChangeSet` for Context `B` with `base_version = Some(V-A1)`, and splice Context `A`'s immutable history into Context `B`.

Cross-Context parent splicing corrupts Scope, Agent, Session, and Forget lineage boundaries and renders audit reconstruction unreliable. This contract closes the pure-architecture specification gap for Issue `#1146` across acceptance, deserialization, and durable replay.

### 1.2 Authority Boundaries

1. **Owner G (Memory Context)** owns the `ContextVersion`, `ContextHead`, and `ContextChangeSet` parent-lineage invariants, explicit parent reference contract, rejection outcomes, and bounded `ParentResolver` port semantics.
2. **Owner F / Storage** owns durable persistence of the authoritative `ContextVersion` store, compare-and-swap (CAS) head advancement, crash recovery, and durable replay enforcement (`#1144`).
3. **Owner I (AuthZ & Scope)** retains sole authority over authorization decisions and Scope validity; this contract does not transfer or weaken Owner I's authority.
4. **Owner D (Memory Brain)** retains sole authority over canonical revision resolution and Forget currentness.
5. **Non-Goals**: This contract does **not** decide whether Context branching is allowed, does **not** authorize `crates/**` code or DDL changes, and does **not** weaken any required check or branch-protection rule.

## 2. Normative Parent Identity and Lineage Invariants (`CVP-01` – `CVP-07`)

### `CVP-01` — Authoritative Parent Resolution Required

Before accepting any non-genesis successor `ContextVersion`, the commit path MUST resolve the referenced parent `ContextVersion` from the **authoritative `ContextVersion` store** (via an explicit `ParentResolver` / authoritative store lookup keyed by the parent version identifier). A caller-supplied `ContextHead` is an untrusted concurrency/optimistic-check token and MUST NEVER be treated as authoritative proof that the parent exists, belongs to the target Context, or carries the claimed sequence.

### `CVP-02` — Same-Context Parent Identity Binding

For every resolved parent `ContextVersion`, the commit path MUST enforce:

- `resolved_parent.context_id == change_set.context_id`
- `resolved_parent.context_id == head.context_id`

If `resolved_parent.context_id != change_set.context_id`, the commit MUST be rejected outright with an explicit cross-Context parent error (`CrossContextParentRejected`), even when `head.context_id == change_set.context_id` and `head.version == change_set.base_version`.

### `CVP-03` — Strict Monotonic Sequence Continuity

For every non-genesis successor, the commit path MUST enforce:

- `resolved_parent.sequence == head.sequence`
- `new_version.sequence == resolved_parent.sequence + 1`

Any sequence mismatch, gap, regression, or overflow MUST fail closed (`ParentSequenceMismatch`) before any state transition occurs.

### `CVP-04` — Explicit Parent Reference and Triple Version-ID Equality

The `ContextChangeSet` / successor acceptance contract MUST carry an explicit resolvable parent version reference (`base_version` / `parent_version_id`, per Owner ruling `#1146` C1) rather than relying solely on an external caller-supplied head. For every non-genesis successor, all three version identifiers MUST match exactly:

- `resolved_parent.version_id == head.version`
- `resolved_parent.version_id == change_set.base_version`
- `new_version.parent_version_id == Some(resolved_parent.version_id)`

If the referenced parent version does not exist in the authoritative store (`ParentVersionNotFound`) or does not equal the authoritative current head (`StaleContextHead`), the commit MUST be rejected.

### `CVP-05` — Genesis Versus Successor Boundary

1. **Genesis (initial version of a Context)**:
   - MUST require `head.version == None`, `change_set.base_version == None`, `head.sequence == 0`, and `new_version.parent_version_id == None` with `new_version.sequence == 1` (or the Context's canonical initial sequence rule defined in `06-memory-context/context-version-contract-convergence.md`, strictly `parent_version_id == None`).
   - MUST verify via the authoritative store that no prior committed `ContextVersion` already exists for `change_set.context_id`; otherwise reject as `StaleContextHead` / `GenesisAlreadyExists`.
   - Any genesis request supplying a non-`None` parent or non-zero head sequence MUST be rejected (`InvalidGenesisParent`).
2. **Non-Genesis Successor**:
   - MUST supply `Some(parent_version_id)` matching a resolvable authoritative `ContextVersion` belonging to the same `context_id` (`CVP-01` – `CVP-04`).
   - Missing, cross-Context, stale, or sequence-inconsistent parents MUST be rejected before committing.

### `CVP-06` — Fail-Closed Atomicity and Idempotency Isolation

Any violation of `CVP-01` – `CVP-05` MUST fail closed with zero observable side effects:

- No `ContextHead` (authoritative or cached) may advance.
- No partial or rejected `ContextVersion` may be persisted or exposed.
- No Context-scoped idempotency record (`#1143`) may be created, mutated, or poisoned by the rejected request.

### `CVP-07` — Deserialization, Durable Replay, and Crash-Recovery Enforcement

Parent identity and lineage invariants (`CVP-01` – `CVP-06`) MUST NOT live solely in in-memory constructors or API entry points. Deserialization of persisted `ContextVersion` records, durable log replay, and crash-recovery reconstruction (`#1144`) MUST re-verify that:

1. Every non-genesis `ContextVersion` references an existing parent `ContextVersion` whose `context_id` equals its own `context_id`.
2. Sequence numbers increase monotonically by `+1` from the resolved parent.
3. Any corrupted or cross-Context spliced record encountered during replay fails closed and halts recovery rather than silently reconstructing a contaminated Context head.

## 3. Canonical Context History Topology

Under this contract, the canonical committed history of a single `Context` is a well-formed, single-Context parent chain rooted at its unique genesis `ContextVersion`. Every `parent_version_id` edge stays strictly inside the same `context_id`. Whether future governance ratifies an explicitly governed multi-branch model within a single `Context` is outside the scope of `#1146`; even under any future governed branch model, cross-Context parent edges remain unconditionally forbidden.

## 4. Binding Adversarial Conformance and Red-Case Matrix

Stage 2 implementation PRs claiming compliance with `#1146` MUST supply automated adversarial tests covering both Owner G bounded `ParentResolver` semantics and Owner F/Storage durable replay (`#1144`), including the Owner-bound red case `commit_rejects_parent_from_other_context`:

| Case ID | Scenario | Expected Normative Outcome |
|---|---|---|
| `commit_rejects_parent_from_other_context` (**Owner-bound red case**) | Context `A` has committed `V-A1`; caller constructs `ContextHead { context_id: B, version: Some(V-A1), sequence: 1 }` and submits `ChangeSet` for `B` with `base_version = Some(V-A1)`. | Rejected (`CrossContextParentRejected`); neither `A` nor `B` head advances; idempotency state unchanged. |
| `commit_rejects_missing_parent_version` | Caller submits successor for Context `B` referencing a `base_version` absent from the authoritative store. | Rejected (`ParentVersionNotFound`); zero state or idempotency mutation. |
| `commit_rejects_wrong_parent_sequence` | Caller supplies valid same-Context parent `V-B1` (sequence `1`) with forged `head.sequence = 5` or `0`. | Rejected (`ParentSequenceMismatch`); zero state or idempotency mutation. |
| `commit_rejects_stale_head_version` | Context `B` has advanced to `V-B2`; caller submits `ChangeSet` anchored to `V-B1`. | Rejected (`StaleContextHead`); head remains `V-B2`. |
| `commit_rejects_genesis_with_parent_or_nonzero_sequence` | Genesis commit supplies `base_version = Some(...)` or `head.sequence != 0`, or targets a Context that already has a genesis version. | Rejected (`InvalidGenesisParent` / `GenesisAlreadyExists`). |
| `replay_rejects_cross_context_parent_splice` | Durable replay / deserialization encounters a `ContextVersion` for `B` whose `parent_version_id` resolves to Context `A`. | Fails closed during replay/recovery; no contaminated head reconstructed. |
| `commit_accepts_valid_same_context_chain` | Context `B` commits genesis `V-B1` (`parent=None`) followed by successor `V-B2` (`parent=Some(V-B1)`, `sequence=parent.sequence+1`). | Accepted; authoritative head advances cleanly and replays identically after restart. |

## 5. Verification Scope and Traceability

- **Delivered by this PR**: Stage 1 pure-architecture contract (`06-memory-context/context-version-parent-identity-and-lineage-contract.md`), synchronized EN/ZH-CN mirrors, and 1-to-1 Work Item `AID-2027-1078` (`14-ai-development/work-items/AID-2027-1078/manifest.yaml`, `prompt-v1.md`, `session-evidence.md`).
- **Deferred to Stage 2 / Storage Track (`#1144`)**: Rust trait/implementation changes in `crates/memory-context/**`, durable `ContextVersion` store CAS/recovery implementation, and executable Rust conformance tests. No runtime code or test execution is claimed as completed by this pure-architecture PR.
