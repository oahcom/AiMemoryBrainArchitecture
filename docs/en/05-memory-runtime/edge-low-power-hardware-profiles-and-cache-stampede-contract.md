---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Normative
  bilingual_counterpart:
    source: 05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md
    zh-CN: docs/zh-CN/05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md
  domain: memory-runtime
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Active
  role: design-specification
  steward: "Architecture Governance"
---
# Edge Low-Power Runtime, Three-Tier Hardware Profiles, and Cache Stampede Prevention Contract
- Document ID: MR-EDGE-CACHE-001
- Source: [Normative source specification](../../../05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md)
- Source revision: 45375d8bd216d6872ee9a95772a1a510cf34b4aa
- Chinese counterpart: [端侧低功耗运行时、三档硬件画像与缓存抗击穿契约](../../zh-CN/05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md) ; Status: Draft / Candidate normative design specification (tracks `#3338`, wave `SR15-04`) ; Owner: Owner F (Memory Runtime — primary), Owner D (WAL checkpoint coordination), Owner C (Edge runtime integration)
## 1. Scope, Cross-Layer Arbitration, and Non-Collision Boundary
This specification closes the architecture gaps tracked by **SR15-04 (`#3338`)** for `05-memory-runtime/` via a standalone zero-collision normative addendum without modifying in-flight locked files (`runtime-scheduling.md`, `working-set-and-cache.md`, `runtime-overview.md`, `README.md`), `decision-register.md`, `architecture-invariants.md`, or any `crates/**` implementation files. ; **Invariant Preservation**: This contract strictly preserves the frozen 24 system invariants (`I-01` through `I-24`) and MUST NOT introduce any new invariant identifier. It enforces **`I-09`** (safe degradation), **`I-13`** (permission revocation enforcement), **`I-15`** (edge graceful degradation), and **`I-20`** (forget fence non-bypass). ; **Sole Source of Truth for Three-Tier CoDel Hardware Profiles**: This document is the sole authoritative definition of the **CoDel Three-Tier Hardware Profile Table** (`Edge-Mobile 20/150ms`, `Edge-Desktop 15/100ms`, `Server 10/100ms`). Downstream specifications (`[SR15-05]`) MUST reference this table for Server Tier parameters and MUST NOT redefine conflicting CoDel targets or intervals. ; **WAL Checkpoint Backstop Arbitration**: Any edge exemption setting `wal_autocheckpoint = 0` MUST remain strictly subordinate to `[SR15-06]` WAL hard ceilings (`64 MiB` soft threshold / `256 MiB` hard threshold).
## 2. `ResourceBudgetCoordinator` and Five-Tier Scheduling Priority
Every runtime deployment MUST run a unified `ResourceBudgetCoordinator` governing admission, queueing, and memory budgets across five strictly ordered priority classes:
| Priority Class | Workload Scope | Thermal / Power Suspension Policy |
| --- | --- | --- |
| `P0_SAFETY_SYNC` | Forget fence propagation (`I-20`), permission revocation (`I-13`), fail-closed safety sync | **Hard-exempt**: MUST NEVER be suspended, deferred, or dropped for power or thermal savings |
| `P1_INTERACTIVE_RECALL` | Foreground interactive recall and context assembly reads | Admitted under CoDel sojourn target; shed only beyond emergency tail bounds |
| `P2_INGEST_COMMIT` | Canonical ingest writes and commit-cursor advancement | Rate-limited in `S2_THROTTLED`; bounded backpressure in `S3_EMERGENCY` |
| `P3_BACKGROUND_COMPILE` | Offline extraction, consolidation, and index enrichment | Paused in `S2_THROTTLED` and `S3_EMERGENCY` |
| `BG_MAINT` | Compaction, WAL passive checkpoints, vector/index maintenance | Paused in `S1_CONSERVE` (low battery) and MUST be paused within `500ms` in `S2_THROTTLED` / `S3_EMERGENCY` |
### 2.1 Sole Authoritative Three-Tier Hardware Profile Table (CoDel + Working-Set RAM)
Every runtime instance MUST bind its admission controller (RFC 8289 CoDel sojourn-time AQM) and working-set memory budget to one of three canonical hardware tiers:
| Hardware Tier | Working-Set RAM Cap | CoDel `TARGET` | CoDel `INTERVAL` | Intended Deployment Class |
| --- | --- | --- | --- | --- |
| `Edge-Mobile` | `48 MiB` | `20ms` | `150ms` | Mobile handsets, wearables, battery- and thermally-constrained devices |
| `Edge-Desktop` | `256 MiB` | `15ms` | `100ms` | Laptops, desktops, local developer workstations |
| `Server` | `1 GiB` | `10ms` | `100ms` | Dedicated server nodes (sole parameter source referenced by `[SR15-05]`) |
- **Sojourn-Time Admission**: CoDel admission MUST measure queue sojourn time rather than raw queue depth so burst absorption remains bounded without per-workload threshold explosion. ; **Edge `wal_autocheckpoint = 0` Conditional Exemption**: Edge tiers (`Edge-Mobile`, `Edge-Desktop`) MAY disable synchronous `wal_autocheckpoint = 0` to prevent foreground write amplification ONLY when both conditions hold: ; 1. `ResourceBudgetCoordinator` schedules bounded background `PASSIVE` checkpoints during idle windows; and ; 2. The coordinator enforces the `[SR15-06]` backstop: once WAL size reaches the `64 MiB` soft threshold it MUST schedule immediate bounded checkpointing, and at the `256 MiB` hard threshold it MUST block new non-`P0` writes fail-closed until WAL size falls below the safe watermark.
## 3. Four-State Power, Thermal, and Memory FSM
`ResourceBudgetCoordinator` MUST implement a deterministic four-state finite state machine driven by OS thermal notifications (Android Thermal Mitigation `MODERATE` / `SEVERE` / `CRITICAL`; Apple Power Notifications thermal state & Low Power Mode) and process memory pressure:
```text
S0_NORMAL <---> S1_CONSERVE <---> S2_THROTTLED <---> S3_EMERGENCY
```
| State | Entry Triggers | Mandatory Runtime Actions |
| --- | --- | --- |
| `S0_NORMAL` | Thermal `NONE`/`LIGHT`, normal battery, RAM `< 70%` of tier cap | All five priority classes active within CoDel `TARGET`/`INTERVAL` |
| `S1_CONSERVE` | Thermal `MODERATE`, OS Low Power Mode, or RAM `70%–85%` of tier cap | Throttle `P3_BACKGROUND_COMPILE` concurrency by 50%; defer non-urgent `BG_MAINT` |
| `S2_THROTTLED` | Thermal `SEVERE` or RAM `85%–95%` of tier cap | Pause `P3_BACKGROUND_COMPILE` and `BG_MAINT`; lower `sqlite3_soft_heap_limit64` to tier soft cap; shed excess `P2_INGEST_COMMIT` |
| `S3_EMERGENCY` | Thermal `CRITICAL` or RAM `> 95%` of tier cap | Pause all `P3` and `BG_MAINT` within `500ms`; enforce `sqlite3_soft_heap_limit64` and invoke `sqlite3_interrupt` on non-`P0` long-running queries to reclaim memory immediately |
- **30-Second Recovery Hysteresis Window**: Downward degradation transitions (`S0 -> S1 -> S2 -> S3`) MUST execute immediately upon trigger detection, whereas any upward recovery transition (`S3 -> S2 -> S1 -> S0`) MUST observe a mandatory **`30s` continuous recovery hysteresis window** to prevent oscillation and thermal flapping. ; **Unconditional `P0_SAFETY_SYNC` Exemption**: Across all states including `S3_EMERGENCY`, `P0_SAFETY_SYNC` operations (forget fence advancement `I-20`, revocation propagation `I-13`) MUST remain 100% admitted and MUST NOT be interrupted by `sqlite3_interrupt` or throttled by CoDel.
## 4. Scan-Resistant Working-Set Eviction and Cache Stampede Prevention
### 4.1 Scan-Resistant Eviction (`S3-FIFO` / `W-TinyLFU`)
- **Default Eviction Policy**: The working-set cache MUST use **S3-FIFO** (small/main/ghost FIFO queues) or an empirically equivalent **W-TinyLFU** admission-filtered eviction policy to prevent one-hit sequential scans from evicting hot working-set entries. ; **Zero Unbounded Metadata Overhead**: Ghost-queue and frequency-sketch metadata MUST be accounted inside the tier's Working-Set RAM Cap (`48 MiB` / `256 MiB` / `1 GiB`).
### 4.2 Stampede Prevention (`XFetch` + Tenant-Isolated Single-Flight)
- **Probabilistic Early Refresh (`XFetch`)**: Hot cache entries approaching TTL expiry MUST use probabilistic early recomputation (`XFetch`) parameterized by recomputation cost and remaining TTL so hot keys refresh asynchronously before synchronized expiration. ; **Per-`tenant+key` Isolated Single-Flight**: Concurrent cache misses on the same key MUST coalesce through a **Single-Flight** coordinator strictly keyed by `(tenant_id, canonical_cache_key)` so at most one origin fetch executes per miss storm while preserving strict tenant isolation (`I-13`). Cross-tenant request coalescing is strictly forbidden (MUST NOT occur).
### 4.3 Formal Promotion of `Cache Fill Publication Gate` and Protected Key Binding
This contract promotes **`Cache Fill Publication Gate`** from `05-memory-runtime/working-set-and-cache.md` `## 18 Open Questions` into a mandatory normative gate and restores full bilingual parity for protected cache key/namespace binding: ; **Mandatory Context & Watermark Key Binding**: Every protected cache key and namespace MUST bind the full execution-context tuple `(tenant_id, agent_id, instance_id, task_id, session_id, environment)` together with monotonic safety watermarks (`commit_cursor`, `forget_fence_generation`, `permission_epoch`). ; **Publication Gate Fail-Closed Rule**: Before any cache fill is published into the shared working set, the `Cache Fill Publication Gate` MUST verify that the entry's bound `forget_fence_generation` and `permission_epoch` are greater than or equal to the node's active authoritative fences; stale or fence-violating fills MUST be discarded fail-closed without becoming visible to readers (`I-13`, `I-20`).
## 5. Falsifiable Stress and Chaos CI Gates (`Gate-SR15-04-A..C`)
| Gate ID | Fault / Stress Injection | Falsifiable Pass Criterion |
| --- | --- | --- |
| `Gate-SR15-04-A` | Inject OS thermal `SEVERE`/`CRITICAL` + memory pressure driving FSM into `S3_EMERGENCY` | All `BG_MAINT` tasks pause within `500ms`, working-set RAM drops within tier soft cap, and `P0_SAFETY_SYNC` forget fences complete `100%` within budget |
| `Gate-SR15-04-B` | Inject `10x` working-set one-time full scan + `200` concurrent hot-key expirations | S3-FIFO hot-set hit-rate degradation `< 5%` and Single-Flight origin fetch amplification `<= 1.05x` |
| `Gate-SR15-04-C` | Static bilingual & structural contract audit | `docs/zh-CN/` mirror contains exact normative parity for `(Agent/instance/task/session/environment)` + watermark/version key binding and formal `Cache Fill Publication Gate` section |
## 6. Primary External Benchmarks and References
- Yang et al., *FIFO Queues are All You Need for Cache Eviction* (SOSP '23, S3-FIFO) ; Einziger et al., *TinyLFU: A Highly Efficient Cache Admission Policy* (arXiv:1512.00727) ; IETF RFC 8289, *Controlled Delay Active Queue Management (CoDel)* ; Vattani et al., *Optimal Probabilistic Cache Stampede Prevention* (VLDB '15, XFetch) ; Android Open Source Project, *Thermal Mitigation* (`MODERATE` / `SEVERE` / `CRITICAL`) ; Apple Developer Documentation, *Responding to Power Notifications* ; SQLite C-Language Interface (`sqlite3_soft_heap_limit64`, `sqlite3_interrupt`)
