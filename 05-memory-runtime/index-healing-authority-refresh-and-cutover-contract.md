---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3249"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure logical Layer-05 IndexHealingController authority refresh and bounded cutover contract."
    usage_status: "Superseded"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Layer-05 IndexHealingController authority-refresh invariants and bounded 3-phase cutover liveness"
    canonical_scope_id: "memory-runtime/index-healing-authority-refresh-and-cutover"
    canonical_scope_keywords:
      - "index-healing"
      - "authority-refresh"
      - "bounded-cutover"
      - "quarantine-livelock"
      - "fail-closed"
    canonical_conflict_status: "None"
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: "docs/en/05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md"
---

# Layer-05 IndexHealingController Authority Refresh and Bounded Cutover Contract

> **SUPERSEDED (Issue #3249 Dual-Canonical Arbitration, 2026-12-12):** This 3-state summary (`RT-IH-CUTOVER-001`) is **Superseded / Non-Canonical / Informative**. The sole Canonical SSOT for Issue `#3249` is [`05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md`](index-healing-authority-refresh-and-bounded-cutover-contract.md), which defines the complete 5-state model (`Healthy`, `Quarantined`, `CatchingUp`, `ShadowRebuilding`, `Verifying`) and preserves `IH-INV-01`/`IH-INV-02`/`CUTOVER_BUDGET_EXHAUSTED` semantics.

- Document ID: RT-IH-CUTOVER-001
- Version: 1.0
- Related issue: #3249
- Status: Normative design; Under-Review pending formal approval.
- Scope: Complete `Healthy / Quarantined / ShadowRebuilding` state-transition matrix, authority-refresh invariants (`IH-INV-01`/`IH-INV-02`), 3-phase bounded catch-up cutover, and `CUTOVER_BUDGET_EXHAUSTED` fail-closed handling.
- Non-claim: This contract defines pure logical runtime invariants only; it does not bind storage engines, implementation languages, or runtime conformance.

## 1. Core invariants (`IH-INV-01` and `IH-INV-02`)

Domain D (`ForgetFence`, `CanonicalCommitCursor`) and Owner I (`PermissionEpoch`) remain the sole authority issuers; Runtime MUST NOT mint or synthesize authority coordinates.

- **`IH-INV-01` (Atomic Authority Refresh on Cutover Drift):** When shadow-rebuild cutover detects that `latest_authority` advanced beyond `build_authority`, the controller MUST reject cutover, return to `Quarantined`, and atomically refresh `authority = latest_authority`. It MUST NOT retain a stale `authority` snapshot across failed cutovers.
- **`IH-INV-02` (Quarantined Convergence without Unreachable Refresh):** When the controller is already in `Quarantined` and replica verification observes `replica_authority == latest_authority`, the controller MUST execute a deterministic authority-refresh and readiness-verification transition; it MUST NOT short-circuit with an unreachable error or leave `authority` permanently pinned to an obsolete snapshot.

## 2. Complete state-transition matrix

| Current state | Event / guard | Next state | Mandatory action |
|---|---|---|---|
| `Healthy` | Drift detected (`replica_authority != latest_authority`) | `Quarantined` | Block reads fail-closed; atomically set `authority = latest_authority` |
| `Quarantined` | Drift check sees `replica_authority == latest_authority` | `Quarantined` / `Healthy` | Atomically refresh `authority = latest_authority`; promote to `Healthy` only after full integrity verification |
| `Quarantined` | Healing job starts | `ShadowRebuilding` | Snapshot `build_authority = latest_authority`; keep serving reads fail-closed |
| `ShadowRebuilding` | Phase 3 cutover succeeds with `shadow_authority == latest_authority` | `Healthy` | Atomically swap active index pointer and publish `authority = latest_authority` |
| `ShadowRebuilding` | Cutover detects `latest_authority > build_authority` within budget | `ShadowRebuilding` | Advance to Phase 2 bounded delta catch-up targeting `latest_authority` |
| `ShadowRebuilding` | Cutover budget exhausted (`CUTOVER_BUDGET_EXHAUSTED`) | `Quarantined` | Abort cutover fail-closed; atomically refresh `authority = latest_authority`; emit `CUTOVER_BUDGET_EXHAUSTED` |

## 3. Three-phase bounded catch-up cutover

To guarantee convergence liveness under sustained writes or Forget advancement without weakening fail-closed safety, shadow healing MUST execute three bounded phases:

1. **Phase 1 — Snapshot Shadow Build:** Build a shadow replica anchored to immutable `build_authority` while keeping reads fail-closed (`Quarantined`).
2. **Phase 2 — Bounded Delta Catch-up:** Apply incremental deltas between `build_authority` and `latest_authority` under strict finite bounds (`max_catchup_rounds`, `max_delta_events`, `max_cutover_duration`). Each round MUST advance `shadow_authority` monotonically.
3. **Phase 3 — Fenced Atomic Cutover:** Acquire a bounded short-lived publication fence, verify `shadow_authority == latest_authority`, and atomically switch active index visibility to `Healthy`.

If any Phase 2/3 bound is exceeded, the controller MUST emit `CUTOVER_BUDGET_EXHAUSTED`, remain fail-closed in `Quarantined` with `authority = latest_authority`, and MUST NOT expose partial shadow state or loop indefinitely against a stale snapshot.

## 4. Acceptance and negative verification matrix (`IH-01`–`IH-06`)

| ID | Scenario | Required result |
|---|---|---|
| `IH-01` | Authority advances during Phase 1 shadow build | Cutover drift refreshes `authority = latest_authority` (`IH-INV-01`); zero stale pinning |
| `IH-02` | `Quarantined` controller observes `replica_authority == latest_authority` | Deterministic authority refresh executes (`IH-INV-02`); zero unreachable branch |
| `IH-03` | Bounded writes occur during Phase 2 catch-up within budget | Shadow catches up monotonically and cuts over atomically to `Healthy` |
| `IH-04` | Sustained write/Forget load exceeds `max_catchup_rounds` or `max_cutover_duration` | Emit `CUTOVER_BUDGET_EXHAUSTED`, stay `Quarantined` fail-closed with refreshed authority |
| `IH-05` | Read arrives during `Quarantined` or `ShadowRebuilding` | Fail closed; zero stale or partial shadow results served |
| `IH-06` | Attempt to mint or backdate authority coordinates locally | Rejected; Domain D / Owner I remain sole authority issuers |

## 5. Change control

Any normative revision MUST ship with synchronized English and Chinese mirrors.
