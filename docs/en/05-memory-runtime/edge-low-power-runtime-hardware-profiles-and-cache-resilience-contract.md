---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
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
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3338"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "EN mirror synchronized 1:1 with root specification for Issue #3338 (SR15-04); pending ratification."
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
    canonical_scope: "Memory Runtime companion specification: edge low-power scheduling, hardware profiles, and cache resilience (SR15-04)"
    canonical_scope_id: "memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract"
    canonical_scope_keywords:
      - "resource-budget-coordinator"
      - "codel"
      - "thermal-fsm"
      - "s3-fifo"
      - "xfetch"
      - "cache-fill-publication-gate"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md"
---

- Source: [Normative source specification](../../../05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md)
- Source revision: 0f22b3791c90e3301a4a342a2a57392ecfe05792

# Edge Low-Power Runtime, Three-Tier Hardware Profiles, and Cache Resilience Contract

- **Status:** `PROPOSED / DRAFT` (pure-architecture companion normative specification; pending Owner F + Owner D + Owner C independent review and ratification)
- **Tracking Issue:** `#3338` (`SR15-04`)
- **Scope & Zero-Collision Boundary:** Companion normative contract under `05-memory-runtime/` complementing `05-memory-runtime/runtime-scheduling.md`, `05-memory-runtime/working-set-and-cache.md`, `05-memory-runtime/runtime-overview.md`, and `05-memory-runtime/README.md` without modifying those locked files while in-flight PRs converge. Strictly adheres to existing invariants `I-09` (Safe Degradation) and `I-15` (Edge Graceful Degradation) within the frozen 24 invariants (`I-01`–`I-24`).

## 1. Authority, Invariants, and Cross-Wave Ownership

1. **Invariant Binding (`I-09`, `I-15`):** Edge and server runtime scheduling, resource shedding, and cache management MUST preserve safety, authorization, and Forget suppression under all power, thermal, and memory pressure regimes. Graceful degradation MAY reduce candidate depth, background throughput, or non-critical cache retention, but MUST NEVER bypass `I` `PermissionEpoch` validation or `D` `ForgetFence` enforcement.
2. **Single Authoritative Owner of the Three-Tier CoDel & Memory Profile Table:** This specification is the sole normative source for the repository-wide hardware profile parameters (`Edge-Mobile`, `Edge-Desktop`, `Server`). Downstream specifications (including `[SR15-05]`) MUST reference this contract's `Server` tier parameters rather than redefining them.
3. **Subordination to WAL Hard Ceilings (`[SR15-06]`):** Conditional edge `wal_autocheckpoint = 0` optimization defined in §2.3 MUST remain strictly subordinate to `[SR15-06]`'s `64 MiB` soft ceiling and `256 MiB` hard ceiling.

## 2. `ResourceBudgetCoordinator` and Three-Tier Hardware Profiles

### 2.1 Unified Five-Level Priority Classes

Every runtime task and background maintenance operation MUST be classified into one of five strictly ordered priority classes governed by a single `ResourceBudgetCoordinator`:

| Priority Class | Workload Scope | Shedding / Throttling Rule |
|---|---|---|
| **`P0_SAFETY_SYNC`** | `ForgetFence` propagation, `PermissionEpoch` revocation invalidation, security tombstones, quarantine barriers | **Unconditionally exempt.** MUST NEVER be suspended, throttled, or deferred by power, thermal, or memory pressure states (`S1`–`S3`). |
| **`P1_INTERACTIVE_RECALL`** | Foreground user/agent interactive recall and activation | Admitted under tier CoDel sojourn target; MAY degrade candidate budget or return explicit partial-completeness flags under `S2`/`S3`. |
| **`P2_INGEST_COMMIT`** | Foreground/near-line ingest and canonical commit handoff | Admitted in `S0`/`S1`; rate-limited in `S2`; deferred or fail-closed backpressured in `S3`. |
| **`P3_BACKGROUND_COMPILE`** | Background memory compilation, distillation, enrichment | Concurrency halved in `S1`; suspended immediately in `S2`/`S3`. |
| **`BG_MAINT`** | Compaction, ANN/FTS5 maintenance, passive WAL checkpoints, non-critical cache warming | Deferred to charging/idle windows in `S1`; suspended within `<= 500 ms` in `S2`/`S3` (except emergency WAL ceiling recovery per §2.3). |

### 2.2 Repository-Unique Three-Tier Hardware & CoDel Admission Profile Table

Queue admission MUST use **Controlled Delay (CoDel, IETF RFC 8289)** active queue management driven by queueing sojourn time rather than static queue-length thresholds:

| Hardware Tier | Working-Set Memory Ceiling | CoDel `TARGET` | CoDel `INTERVAL` | SQLite Soft Heap Limit Strategy |
|---|---|---|---|---|
| **`Edge-Mobile`** | `48 MiB` | `20 ms` | `150 ms` | `sqlite3_soft_heap_limit64` capped at tier working-set budget (tightened further in `S2`/`S3`) |
| **`Edge-Desktop`** | `256 MiB` | `15 ms` | `100 ms` | `sqlite3_soft_heap_limit64` capped at tier working-set budget (tightened further in `S2`/`S3`) |
| **`Server`** *(sole authoritative source for `[SR15-05]`)* | `1 GiB` | `10 ms` | `100 ms` | `sqlite3_soft_heap_limit64` capped at tier working-set budget; strict per-tenant isolation |

- When queue sojourn time exceeds `TARGET` continuously for `INTERVAL`, `ResourceBudgetCoordinator` MUST shed lowest-priority eligible work (`BG_MAINT` → `P3` → `P2`) first and emit structured backpressure telemetry. `P0_SAFETY_SYNC` MUST NEVER be dropped by CoDel.

### 2.3 Conditional Edge `wal_autocheckpoint = 0` Exemption

On `Edge-Mobile` and `Edge-Desktop` deployments, disabling SQLite automatic inline checkpointing (`PRAGMA wal_autocheckpoint = 0`) MAY be enabled to prevent foreground write amplification **ONLY IF** all three conditions are continuously enforced:

1. **Bounded Idle `PASSIVE` Checkpointing:** `ResourceBudgetCoordinator` MUST schedule bounded `PRAGMA wal_checkpoint(PASSIVE)` passes during idle or low-contention windows so interactive `P1_INTERACTIVE_RECALL` threads are never blocked.
2. **Mandatory `[SR15-06]` WAL Soft/Hard Ceilings:**
   - At `>= 64 MiB` WAL size (soft threshold), `ResourceBudgetCoordinator` MUST immediately elevate background checkpointing ahead of `P3_BACKGROUND_COMPILE`.
   - At `>= 256 MiB` WAL size (hard threshold), the runtime MUST fail closed on non-`P0` writes and force bounded checkpointing until WAL size drops strictly below the safe threshold.
3. **Zero Safety Regression:** Disabling `wal_autocheckpoint` MUST NEVER delay `P0_SAFETY_SYNC` durability barriers or `ForgetFence` persistence.

## 3. Four-State Power, Thermal, and Memory Pressure FSM

`ResourceBudgetCoordinator` MUST maintain a deterministic four-state machine driven by OS thermal notifications (Android Thermal Mitigation `MODERATE`/`SEVERE`/`CRITICAL`; Apple thermal state `Nominal`/`Fair`/`Serious`/`Critical` and Low Power Mode) and memory-pressure callbacks:

| State | Entry Trigger (Immediate Upward Escalation) | Required Runtime Actions | Allowed Priority Classes |
|---|---|---|---|
| **`S0_NORMAL`** | Thermal `Nominal`, battery normal, memory `< 75%` tier ceiling | Full nominal scheduling and CoDel admission | `P0`, `P1`, `P2`, `P3`, `BG_MAINT` |
| **`S1_CONSERVE`** | Low Power Mode OR Thermal `MODERATE`/`Fair` OR memory `>= 75%` tier ceiling | Defer `BG_MAINT` to idle/charging; halve `P3` concurrency; tighten cache admission | `P0`, `P1`, `P2`, throttled `P3`, deferred `BG_MAINT` |
| **`S2_THROTTLED`** | Thermal `SEVERE`/`Serious` OR memory `>= 85%` tier ceiling | Suspend `P3` and `BG_MAINT`; tighten `sqlite3_soft_heap_limit64` to `75%` of tier ceiling; preempt long non-`P0` SQLite queries via `sqlite3_interrupt` | `P0`, degraded `P1`, rate-limited `P2` |
| **`S3_EMERGENCY`** | Thermal `CRITICAL` OR OS critical memory warning OR memory `>= 95%` tier ceiling | Suspend all `P2`/`P3`/`BG_MAINT` within `<= 500 ms`; evict non-essential working-set entries; lower `sqlite3_soft_heap_limit64` to emergency floor; invoke `sqlite3_interrupt` on non-`P0` queries | **`P0_SAFETY_SYNC` (unconditionally admitted)** + minimal fail-safe `P1` if within floor |

### 3.1 Escalation and `30s` Recovery Hysteresis Rules

1. **Immediate Escalation (`0s` Delay):** Upward transitions (`S0 -> S1 -> S2 -> S3`, or direct jump to `S3_EMERGENCY` upon `CRITICAL` signal) MUST execute immediately with zero debounce delay.
2. **Monotonic Step-Down with `30s` Hysteresis:** Downward recovery (`S3 -> S2 -> S1 -> S0`) MUST step down one state at a time and MUST NOT transition until all thermal, power, and memory pressure signals remain strictly below the lower state's recovery threshold continuously for at least **`30 seconds` (`30s`)**. This anti-flapping hysteresis prevents thermal/memory oscillation.
3. **Unconditional `P0_SAFETY_SYNC` Exemption:** Even in `S3_EMERGENCY`, `P0_SAFETY_SYNC` Forget fences and permission revocations MUST remain admitted and complete within their safety budget.

## 4. Scan-Resistant Working-Set Eviction and Stampede Prevention

1. **Scan-Resistant Eviction (`S3-FIFO` / `W-TinyLFU`):** Working-set and read-through caches MUST employ **S3-FIFO** (default, Yang et al., SOSP '23) or an equivalent **W-TinyLFU** (Einziger et al., arXiv:1512.00727) eviction policy so one-hit-wonder bulk scans cannot evict hot working-set entries. Pure LRU without scan resistance is prohibited for shared or bounded edge caches.
2. **Probabilistic Early Refresh (`XFetch`):** Hot cache entries MUST implement **XFetch** probabilistic early recomputation (Vattani et al., VLDB '15), triggering asynchronous refresh when $t_{\text{now}} - \Delta \cdot \beta \cdot \ln(\text{rand}(0,1)) \ge t_{\text{expiry}}$, preventing synchronized TTL-expiry stampedes without static jitter hacks.
3. **Tenant+Key-Isolated Single-Flight Coalescing:** Concurrent misses MUST coalesce through a **Single-Flight** coordinator keyed strictly by the full security-and-freshness composite key (`tenant_id + principal_id + canonical_scope_set + context_dimensions + key + PermissionEpoch + ForgetFenceGeneration`). Cross-tenant, cross-principal, or cross-epoch coalescing is strictly prohibited (`MUST NOT`).

## 5. Promoted Normative Clauses for Working-Set Cache Security

This section promotes the previously misplaced `Cache Fill Publication Gate` (from `05-memory-runtime/working-set-and-cache.md` `## 18 Open Questions`) into a binding normative requirement and establishes full bilingual parity for protected cache key binding (closing the missing L98 security clause in `docs/zh-CN/05-memory-runtime/working-set-and-cache.md`):

### 5.1 Formal `Cache Fill Publication Gate` (Normative)

Immediately before publishing any cache fill (after source read/materialization and before the entry becomes visible or reusable), Runtime (`F`) MUST revalidate the current `I` `PermissionEpoch` through `I` and the current `D` `ForgetFenceGeneration`/`ForgetFenceCursor` through `D`. If either value has advanced, the target or lineage is covered by the fence, either authority is unavailable, or the result cannot be authoritatively verified, `F` MUST discard the fill and fail closed; it MUST NOT publish, expose, or later reuse the entry. A prior read-time check, cancellation, notification, or `F`-local invalidation is not a substitute for this publication-time check. Publication MUST execute across an authoritative-version-bound linearizable publication boundary binding validated `PermissionEpoch` and `ForgetFenceGeneration`/`ForgetFenceCursor` to the atomic visibility transition; if either advances in the `T1 check -> T2 advance -> T3 publish` window, `F` MUST reject publication, quarantine or discard the staged entry, and fail closed.

### 5.2 Protected Key & Namespace Binding Clause (Normative Bilingual Parity)

Protected keys and namespaces MUST bind all applicable dimensions: `Agent/instance/task/session/environment`, `index+partition+generation+watermark+coverage/schema`, normalized `query/filter fingerprint`, retrieval configuration version, temporal validity bucket, and `Evidence` access class. If any required dimension is unavailable, cache admission MUST be forbidden. A cache key is NEVER authorization: every cache hit MUST revalidate `I` `PermissionEpoch`, `D` fence/lifecycle state, and independent `Evidence`/`Provenance` authorization before returning data.

## 6. Falsifiable Stress and Chaos CI Acceptance Gates

| Gate ID | Fault Injection / Stress Scenario | Falsifiable Pass Criterion |
|---|---|---|
| **`Gate-SR15-04-A`** | **Four-State Thermal & Memory Fault Injection:** Inject `SEVERE`/`CRITICAL` thermal events and memory pressure driving transitions to `S3_EMERGENCY`, followed by brief pressure dips `< 30s` and sustained recovery `>= 30s` | Assert all `BG_MAINT` pauses within `<= 500 ms`, RSS/heap returns within tier soft ceiling via `sqlite3_soft_heap_limit64`/`sqlite3_interrupt`, premature bounce-back `< 30s` is blocked by hysteresis, and `P0_SAFETY_SYNC` Forget fences complete `100%` within budget |
| **`Gate-SR15-04-B`** | **Scan Pollution & Cache Stampede Stress:** Inject a `10x` working-set-size sequential one-hit scan concurrently with `200` parallel hot-key expirations | Assert S3-FIFO hot-set hit-rate drop `< 5%` vs. clean baseline, and tenant+key Single-Flight + XFetch origin fetch amplification `<= 1.05x` with `0` cross-tenant coalescing |
| **`Gate-SR15-04-C`** | **Bilingual Security Clause Integrity Gate:** Automated structural and parity verification across root, `docs/en/`, and `docs/zh-CN/` mirrors | Assert `docs/zh-CN/` contains the exact normative equivalent of the L98 protected key/namespace multi-tenant & context binding clause (§5.2) and that `Cache Fill Publication Gate` (§5.1) resides in a formal normative section rather than Open Questions |

## 7. Primary Authoritative References & Deferred Cross-Links

- [Yang et al., FIFO Queues are All You Need for Cache Eviction (SOSP '23, S3-FIFO)](https://www.cs.cmu.edu/~rvinayak/papers/s3-fifo-sosp-2023-fifo-queues-are-all-you-need-for-cache-eviction.pdf)
- [Einziger et al., TinyLFU: A Highly Efficient Cache Admission Policy (arXiv:1512.00727)](https://arxiv.org/pdf/1512.00727)
- [IETF RFC 8289: Controlled Delay Active Queue Management (CoDel)](https://www.rfc-editor.org/info/rfc8289/)
- [Vattani et al., Optimal Probabilistic Cache Stampede Prevention (VLDB '15, XFetch)](https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf)
- [Android Thermal Mitigation](https://source.android.com/docs/core/power/thermal-mitigation)
- [Apple: Responding to Power Notifications](https://developer.apple.com/cn/documentation/xcode/responding-to-power-notifications)
- [SQLite C-Language Interface (`sqlite3_soft_heap_limit64` / `sqlite3_interrupt`)](https://www.sqlite.org/capi3ref.html)
- **Deferred Cross-Link Synchronization (Zero-Collision Policy):** Direct cross-link updates to `05-memory-runtime/runtime-scheduling.md`, `05-memory-runtime/working-set-and-cache.md`, `05-memory-runtime/runtime-overview.md`, and `05-memory-runtime/README.md` (currently modified by in-flight open PRs) are deferred to a follow-up pointer-sync commit once those PRs merge.
