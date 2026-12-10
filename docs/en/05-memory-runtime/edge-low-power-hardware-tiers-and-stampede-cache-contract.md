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
      last_verification_note: null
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
    source: "05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md"
---
# Edge Low-Power Runtime, Three-Tier Hardware Profiles & Stampede-Resistant Cache Contract (SR15-04)

- Document ID: MEMORY-RUNTIME-SR15-04
- Version: 1.0
- Status: Draft (Pending Owner F / Owner D / Owner C sign-off)
- Owner: Memory Runtime (Owner F)
- Source: [05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md](../../../05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md)
- Source revision: 5b65bce211fb7c7d1d553ca5005c8b8f5dbab266
- Tracks: #3338 (SR15-04), Invariants `I-09` (safe degradation) & `I-15` (graceful edge degradation), referenced by `SR15-05` & bounded by `SR15-06` WAL ceilings
- Scope: Standalone Pure-Arch runtime contract; zero collision with active edits on `runtime-scheduling.md`, `working-set-and-cache.md`, `runtime-overview.md`, or `README.md`; zero physical code bindings.

## 1. `ResourceBudgetCoordinator` & Authoritative Three-Tier Hardware Profiles

1. **Five-Tier Priority Scheduler**: `P0_SAFETY_SYNC` (forget fences & safety revocations; NEVER suspended for power saving) > `P1_INTERACTIVE_RECALL` > `P2_INGEST_COMMIT` > `P3_BACKGROUND_COMPILE` > `BG_MAINT` (compaction & index maintenance).
2. **Authoritative CoDel & Working-Set Profile Table** (sole repository authority; `SR15-05` references the `Server` tier without redefining it):

| Tier | Working-Set Memory Ceiling | CoDel `TARGET` | CoDel `INTERVAL` |
| --- | --- | --- | --- |
| `Edge-Mobile` | `48 MiB` | `20 ms` | `150 ms` |
| `Edge-Desktop` | `256 MiB` | `15 ms` | `100 ms` |
| `Server` | `1 GiB` | `10 ms` | `100 ms` |

3. **Edge `wal_autocheckpoint = 0` Conditional Exemption**: Edge tiers MAY set `wal_autocheckpoint = 0` to eliminate interactive write amplification ONLY IF `ResourceBudgetCoordinator` executes bounded idle-window `PASSIVE` checkpoints and strictly enforces `SR15-06` ceilings (`64 MiB` soft / `256 MiB` hard WAL cap).

## 2. Four-State Power / Thermal / Memory FSM

- **State Progression & Hysteresis**: `S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY` with a mandatory `30 s` recovery hysteresis window to prevent thermal oscillation.
- **Reclamation & Safety Exemption**: In `S2_THROTTLED` / `S3_EMERGENCY`, suspend `P3_BACKGROUND_COMPILE` and `BG_MAINT`, enforce tier soft-heap reclamation (`sqlite3_soft_heap_limit64`) and preempt long queries (`sqlite3_interrupt`), while **unconditionally admitting `P0_SAFETY_SYNC`** (`I-09`, `I-15`).

## 3. Scan-Resistant Working-Set Eviction, Stampede Prevention & Publication Gate

1. **Eviction & Anti-Stampede**: Default working-set eviction uses **S3-FIFO** (or equivalent **W-TinyLFU**) for scan resistance. Hot entries use **XFetch** probabilistic early refresh combined with `tenant + key`-isolated **Single-Flight** coalescing.
2. **Normative Cache Fill Publication Gate** (elevated from Open Questions): Cache fills MUST pass scope/fence validation before publication. Every protected cache key and namespace MUST bind `(Agent, instance, task, session, environment)` together with authoritative watermark/version tags in both EN and ZH contracts.

## 4. Falsifiable Verification Gates

- **Gate-SR15-04-A (Thermal/Memory Fault Injection)**: Inject `SEVERE/CRITICAL` thermal and memory pressure into `S3_EMERGENCY`; assert all `BG_MAINT` pauses within `500 ms`, heap returns below tier ceiling, and `P0_SAFETY_SYNC` forget fences complete 100% within budget.
- **Gate-SR15-04-B (Scan Pollution & Stampede Stress)**: Inject a `10x` working-set one-shot scan and `200` concurrent hot-key expirations; assert S3-FIFO hot hit-rate drop `< 5%` and Single-Flight origin amplification `<= 1.05x`.
- **Gate-SR15-04-C (Bilingual Security Binding Parity)**: Assert EN and ZH contracts both normatively enforce `(Agent, instance, task, session, environment)` + watermark/version key binding and locate `Cache Fill Publication Gate` in a normative section.
