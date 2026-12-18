---
document_metadata:
  domain: "memory-runtime"
  role: "design-specification"
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-09"
      last_verification_note: "Design contract only; implementation conformance and acceptance tests remain unverified."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes:
        - "05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md"
      supersession_reason: "Arbitrates Issue #3249 dual-Canonical conflict: this 5-state contract (Healthy, Quarantined, CatchingUp, ShadowRebuilding, Verifying) supersedes the incomplete 3-state summary RT-IH-CUTOVER-001."
      effective_date: "2026-12-12"
  authority:
    canonical_status: "Canonical"
    canonical_scope: "Index Healing Authority Refresh and Bounded Cutover Contract"
    canonical_scope_id: "memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract"
    canonical_scope_keywords:
      - "index-healing"
      - "authority-refresh"
      - "bounded-cutover"
      - "quarantine"
    canonical_conflict_status: "None"
    normative_status: "Normative"
  bilingual_counterpart:
    en: "docs/en/05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md"
    zh-CN: "docs/zh-CN/05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md"
---

# Index Healing Authority Refresh and Bounded Cutover Contract

## 1. Identity, status, and scope

- Domain: Memory Runtime (05-memory-runtime), Owner F.
- Contract class: normative runtime architecture specification; design review pending.
- Issue: Layer-05 #3249, IndexHealingController stale-authority quarantine livelock.
- Supersession (SSOT arbitration): Sole Canonical 5-state SSOT (`Healthy`, `Quarantined`, `CatchingUp`, `ShadowRebuilding`, `Verifying`) for `#3249`, superseding `05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md` (`RT-IH-CUTOVER-001`) while preserving its `IH-INV-01`/`IH-INV-02`/`CUTOVER_BUDGET_EXHAUSTED` fail-closed semantics.
- Baseline: 3bb398e6f0df16377dda100061e5544ecfb274d5.
- Implementation posture: this document records verified divergence and defines the target contract. It changes zero files under crates/**. Runtime implementation and regression tests are separate follow-up work.
- Boundary: F owns index healing, projection catch-up, shadow validation, and cutover. D/I/G authority is not transferred to F.
- Status: Under-Review. Implementation conformance and operational measurements remain unverified.

This is a new specification. It does not assert that the current Rust implementation conforms. Design requirements, documentation-gate success, and implementation acceptance are distinct evidence classes.

### 1.1 Applicability and non-goals

This contract applies to every F-owned index namespace and partition that can become eligible for retrieval after healing. It applies to drift detection, startup reconciliation, explicit repair, and recovery after failed cutover.

It does not authorize serving from a stale index during healing; reconstructing upstream authority from a local watermark; weakening D-owned Forget suppression or I-owned permission checks; treating failed verification as a retryable read; or creating a standalone crate for the controller.

### 1.2 Normative language

- MUST / MUST NOT are mandatory invariants.
- SHOULD / SHOULD NOT are defaults unless a reviewed exception is recorded.
- MAY describes an implementation choice that preserves every invariant.
- Unknown or unavailable authority is not equivalent to empty or unchanged authority.

## 2. Verified source evidence and implementation divergence

The following observations are pinned to the baseline commit above. They describe checked-in implementation, not normative approval of that implementation.

### 2.1 Five-state definition

Source: crates/memory-runtime/src/index_healing.rs:6-12.

The controller defines five states: Healthy, Quarantined, CatchingUp, ShadowRebuilding, and Verifying. A conforming specification must include all five. A three-state summary is incomplete and cannot define the transition relation.

### 2.2 Drift-detection short-circuit

Source: crates/memory-runtime/src/index_healing.rs:129-145.

The method validates replicas and then checks whether the controller is already Healthy. For a non-Healthy controller it returns NotQuarantined before assigning the newly observed authority to self.authority.

Therefore a controller already Quarantined can observe replicas that validate against a newer authority and still retain its previous authority snapshot. Successful validation does not refresh the stored authority because the non-Healthy early return precedes the assignment.

### 2.3 Split quarantine semantics

Source: crates/memory-runtime/src/index_healing.rs:147-156.

quarantine() changes state and clears catch-up/shadow payload but does not accept or refresh authority. quarantine_with_authority(authority) updates authority and then quarantines. These encode one logical transition through two semantically different entry points. A caller can enter quarantine without binding the state to the authority that triggered it.

### 2.4 Atomic-switch failure path

Source: crates/memory-runtime/src/index_healing.rs:288-333.

atomic_switch receives latest_authority. At line 315, a failed final replica-watermark check calls self.quarantine() rather than refreshing from latest_authority.

Together with the early return at lines 129-145, this forms the stale-authority livelock:
1. Final verification observes an authority/watermark mismatch.
2. The controller re-enters quarantine but retains old authority.
3. A later drift check observes replicas valid under newer authority.
4. The non-Healthy early return prevents storing the newer authority.
5. Retries continue against stale controller authority and cannot progress.

This is a deterministic livelock path when the same stale authority is retained across retries. This PR specifies the state/authority contract; it does not claim to repair Rust implementation.

### 2.5 Evidence limits

The source does not establish production frequency, timing, throughput, or the exact external trigger sequence. No numeric retry budget, latency threshold, or backlog limit is inferred here. Those values require workload measurements and an explicit operational owner.

### 2.6 Partition comparability implementation divergence

Source: `crates/memory-runtime/src/index_healing.rs:364-373` at the pinned baseline.

The current replica checks compare `replica.applied_through.value()` with `authority.commit_cursor.value()` and `replica.applied_fence_cursor.value()` with `authority.forget_fence_cursor.value()`. These are scalar `.value()` comparisons. Although adjacent checks validate partition membership and compare `permission_epoch`, the cursor comparisons themselves do not carry and compare the complete identity tuple `(authority, epoch, tenant, shard/partition)`. This is a read-only implementation divergence, not a claim that the source performs no scope checks at all. IH-12 requires full identity comparability before ordering either cursor.

## 3. Single authority and ownership matrix

F consumes upstream authority and owns only its projection state.

| Concern | Authority owner | F responsibility | Forbidden F behavior |
|---|---|---|---|
| Canonical commit order and cursor | D | Consume scoped current position | Mint, advance, or repair canonical cursor |
| Forget Fence cursor/generation | D | Enforce currentness and suppress fenced lineage | Issue, infer, or certify Fence |
| Permission epoch and authorization | I | Revalidate supplied permission context | Mint epoch or infer permission from cache |
| Source/index projection and IndexWatermark | F | Build, verify, publish, report progress | Treat projection progress as source truth |
| ContextVersion and Context mutation | G | Consume authorized read-only references | Mutate Context or claim version authority |
| AggregateRevision / LifecycleEventCursor | Declared owner | Preserve type and scope | Fold into generic integer |

### 3.1 Authority tuple and monotonicity

Every authority observation must carry sufficient scope. The minimum comparison identity is (authority, epoch, tenant, shard/partition). Additional namespace, schema, stream, or generation dimensions defined by the source contract also participate.

For the same scope tuple, a newly accepted authority snapshot must be monotonic under the source owner's comparison rule. Older or incomparable observations must not replace a newer accepted snapshot. A monotonicity violation preserves quarantine and reports a typed conflict. Never choose a larger-looking scalar or use wall-clock time as a tie-breaker.

### 3.2 One authority slot

A controller has one effective authority snapshot for its active scope. Snapshot identity, epoch, and partition scope are fields of that one value, not independently mutable shadow copies. A new scope requires an explicit fenced migration; an old controller must not be silently repurposed.

## 4. Algebraic state-payload model

The implementation should represent state and phase-specific payload as one algebraic value or equivalent type-safe tagged representation. It must not permit arbitrary combinations of independent state, shadow, caught-up, and authority fields.

### 4.1 State invariants

| State | Required payload | Forbidden payload | Read service |
|---|---|---|---|
| Healthy | Verified authority, published index identity, committed generation | In-flight shadow, stale catch-up marker | Allowed, subject to D/I checks |
| Quarantined | Latest accepted authority observation, reason and scope | Publishable shadow, caught-up=true | Denied |
| CatchingUp | Authority snapshot, snapshot base watermark, bounded delta cursor, budget | Published-as-current claim | Denied |
| ShadowRebuilding | Authority snapshot, base watermark, isolated shadow identity | Shadow visible to retrieval | Denied |
| Verifying | Authority snapshot, shadow identity, base and tail watermarks, validation evidence | Mutable unvalidated publication | Denied |

### 4.2 Derived flags and generation

caught_up is derived from catch-up payload and watermarks; it is not an independent source of truth. Missing or stale catch-up payload cannot coexist with caught_up=true.

shadow exists only in ShadowRebuilding or Verifying. It is absent in Healthy, Quarantined, and CatchingUp, unless a non-publishable diagnostic artifact is explicitly modeled in a separate non-authoritative store.

generation is the committed publication generation. It changes only at successful linearization. Failed attempts, quarantine, rebuild restart, and verification retry do not increment it.

### 4.3 One quarantine operation

There must be one semantic quarantine transition accepting the triggering authority observation, reason, and scope. Drift-detection failures and atomic-switch failures use the same operation.

Every authority-observation-driven entry or re-entry into Quarantined must:
1. Validate scope and authority comparability.
2. Monotonically accept the newest valid authority observation.
3. Retain the previous accepted authority only when the new observation is older or incomparable, and record the conflict.
4. Invalidate and clear the previous shadow payload.
5. Clear catch-up progress and any caught_up representation.
6. Record a typed reason and affected scope.
7. Deny read service before returning.

Callers must not choose between quarantine() and quarantine_with_authority() to decide whether authority is refreshed. There is one transition and one contract.

## 5. Complete five-state transition relation

| From | Event / guard | To | Required action |
|---|---|---|---|
| Healthy | Drift, invalid replica, authority uncertainty | Quarantined | Capture observation; revoke derived eligibility |
| Healthy | Valid unchanged authority and replicas | Healthy | No-op; preserve generation |
| Quarantined | New comparable authority accepted | CatchingUp | Start scoped snapshot/catch-up attempt |
| Quarantined | Explicit bounded retry (current authority revalidated) | CatchingUp | Revalidate D/I authority, scope tuple, and cursor comparability; start fresh bounded budget; never reuse prior shadow or catch-up payload |
| Quarantined | Authority unavailable, stale, incomparable | Quarantined | Remain isolated; record typed failure |
| CatchingUp | Base snapshot established | ShadowRebuilding | Create isolated shadow bound to snapshot |
| CatchingUp | Budget exceeded or authority advances | Quarantined | Refresh if valid; discard progress |
| ShadowRebuilding | Build complete under unchanged authority | Verifying | Freeze candidate evidence and watermarks |
| ShadowRebuilding | Build failure, Fence, permission, or scope drift | Quarantined | Invalidate shadow and restart from authority |
| Verifying | All final checks pass under same authority | Healthy | Atomically publish; increment generation |
| Verifying | Authority advances or any check fails | Quarantined | Re-enter with latest valid authority; do not publish |
| Any non-Healthy | Read request | Same state | Deny; no fallback to old index |
| Any state | Process restart | Recovered state or Quarantined | Revalidate persisted authority before serving |

### 5.1 Transition completeness and retry

Every event has one explicit transition or explicit rejection. An unlisted transition is rejected and remains non-readable. A default branch must never coerce an unknown state into Healthy.

Retries are progress attempts, not permission to reuse stale authority. Each attempt is bound to one authority snapshot and one scope. If authority changes, the attempt is obsolete and cannot publish.

An explicit bounded retry is distinct from a §6.3 equal-authority idempotent refresh: an equal-authority observation refreshes in place and preserves Quarantined without automatically exiting isolation, whereas an explicit bounded retry revalidates the currently accepted D/I authority, complete scope tuple `(authority, epoch, tenant, shard/partition)`, and cursor comparability before entering CatchingUp with a fresh independent budget and zero reuse of prior shadow or catch-up payloads.

## 6. Quarantine authority-refresh protocol

The refresh operation is the only entry point for observation-driven quarantine.

### 6.1 Input validation

The operation receives a typed authority snapshot, authority identity and epoch, tenant and partition scope, observation reason, and optional source watermark evidence. It validates all required fields before mutating state.

Missing authority, missing scope, malformed partition identity, and incomparable epoch are fail-closed outcomes.

### 6.2 Ordering and atomicity

The transition must not expose a state in which old shadow data remains eligible while authority is refreshed. It first revokes read/publication eligibility, then accepts a monotonic authority update, clears phase payloads, and records Quarantined.

The externally observable result is atomic: either the prior Healthy state remains valid because no drift was accepted, or the controller is quarantined with no stale shadow eligible for service.

### 6.3 Newer, equal, older, incomparable

| Observation | Required result |
|---|---|
| Newer, same scope | Accept as latest authority; clear stale attempt payload |
| Equal, same scope | Idempotent refresh; preserve quarantine and clear unsafe payload (does not auto-exit quarantine; recovery requires newer authority or §5 explicit bounded retry) |
| Older, same scope | Reject regression; remain quarantined |
| Different tenant/partition | Reject scope substitution; remain quarantined |
| Different authority or epoch | Require owner-defined migration; do not compare as same stream |
| Missing or unknown | Remain quarantined; typed unavailable/unknown result |

## 7. Bounded incremental catch-up

Healing uses a base snapshot and bounded delta tail. It does not require an unbounded full rebuild on every retry.

### 7.1 Snapshot base watermark

The snapshot base watermark identifies the exact source position represented by the isolated projection. It is scoped to the same authority, epoch, tenant, and partition.

The base is evidence of the snapshot input boundary. It does not prove the current tail is caught up, Forget Fence is satisfied, or permissions remain valid.

### 7.2 Bounded delta tail

After the base snapshot, the controller consumes a bounded tail of source changes. The tail cursor is contiguous under its declared cursor contract. Gaps, conflicting duplicates, unorderable events, or scope changes invalidate the attempt.

### 7.3 Mandatory bounded write-quiescence and cutover admission barrier

A partition-scoped **Bounded Write-Quiescence / Cutover Admission Barrier is mandatory (MUST)**. It is not an optional budget item and MUST NOT be disabled by deployment policy.

The controller performs bounded incremental catch-up while writes continue. It MUST request the partition barrier when either (a) `delta_lag <= L_quiesce`, where `L_quiesce` is the configured quiescence threshold, or (b) the bounded incremental catch-up reaches `K_max` rounds. Reaching `K_max` forces barrier admission; it does not authorize indefinite retries or publication with an unbounded tail.

The barrier is partition-scoped and uses a monotonically ticketed FIFO admission queue. `BarrierRequested` is the enqueue event and receives the next partition ticket. This is `fair barrier admission`: tickets are granted in enqueue order, without priority bypass or overtaking. Once a barrier request is enqueued, every subsequently arriving write for that partition and every subsequently arriving D-owned `ForgetFence` advancement request MUST queue behind that barrier ticket; neither may insert ahead of it (anti-starvation write-preferring prohibition). Only writes and ForgetFence updates already in flight before `BarrierRequested` may complete ahead of the barrier, and the barrier MUST wait for all such predecessors to drain before it is granted. D remains the sole owner and issuer of ForgetFence; F may request and consume the barrier but MUST NOT mint, delay outside the owner-defined queue, rewrite, or suppress D authority. The barrier does not weaken I authorization or any currentness check.

Two independent clocks bound admission and ownership. `T_admit_max` starts when `BarrierRequested` is enqueued and ends only when every predecessor in-flight operation has drained and exclusive partition admission is granted (`BarrierGranted`). `T_barrier_max` starts at `BarrierGranted` and ends when authority revalidation and final drain complete, atomic cutover publication (or abort) is decided, and the exclusive barrier is released (`BarrierReleased`). Time spent waiting for admission is never charged to `T_barrier_max`, and time spent holding the granted barrier is never charged to `T_admit_max`.

Once the barrier is granted, the controller MUST refresh the latest D/I authority evidence, drain the final bounded contiguous delta tail, validate the complete `(authority, epoch, tenant, shard/partition)` identity, recheck ForgetFence and PermissionEpoch, and atomically execute `Verifying -> Healthy` before `T_barrier_max` expires. The atomic publication binds the verified shadow, latest accepted authority, and strictly next `generation`. Writes and authority changes ordered after the barrier are processed after cutover and remain subject to normal D/I preflight and Forget suppression before any read is served.

### 7.4 Monotonic incremental baseline and bounded exhaustion

The persisted, validated Snapshot Base projection MUST be monotonic and durable across ordinary concurrent writes. Normal writes advance only the bounded delta tail; they MUST NOT unconditionally discard or rebuild the already-validated Snapshot Base. The base may be invalidated only when its authority/scope is no longer valid, including a D-owned `ForgetFence` or I-owned `PermissionEpoch` advancement that affects the projection.

On such advancement, the controller MUST fail closed: invalidate or isolate affected lineage and any invalid Shadow, refresh authority monotonically from its owner, establish a new bounded delta tail, and request the mandatory barrier no later than `K_max` rounds. Under fair barrier admission, this gives a finite cutover window despite continuing write/Forget traffic: updates ordered before the granted barrier are incorporated; later updates are ordered after the cutover boundary and are checked before serving affected reads.

If either `T_admit_max` or `T_barrier_max` expires, the controller MUST cancel the queued request or release the held barrier, MUST NOT publish, MUST retain the old authoritative index pointer unchanged, discard/isolate the invalid Shadow, enter `Quarantined(latest_authority)`, keep reads denied, and report typed `CutoverBudgetExhausted` with partition, lag, rounds, which timer expired, and elapsed budget. Never fall back to serving an old or partially verified projection as a successful cutover. Assuming every predecessor in-flight operation has a bounded execution time and ticketed FIFO admission is enforced, a queued cutover request is admitted within `T_admit_max` and reaches successful publication or fail-closed quarantine within a further `T_barrier_max`; therefore it necessarily converges within `T_admit_max + T_barrier_max`. A deployment MUST publish measured values, units, owner, and rollback behavior for `L_quiesce`, `K_max`, `T_admit_max`, and `T_barrier_max` before enabling healing.

## 8. Dual-watermark verification and linearized cutover

### 8.1 Independent watermarks

Cutover validates both Snapshot Base Watermark (the source boundary represented by the shadow snapshot) and Delta Tail Watermark (the last contiguous change incorporated into the shadow). The final check compares the tail against latest source authority in the same scope. Neither watermark substitutes for the other.

### 8.2 Verification preconditions

Before publication, establish that authority identity, epoch, tenant, and partition are unchanged; base snapshot is valid; delta tail is contiguous and sufficient; all required partitions exist; no D-owned Forget Fence was violated or resurrected; I-owned PermissionEpoch remains current for the read scope; candidate shadow passed structural/content validation; and cutover generation is the expected predecessor.

### 8.3 Linearization point

Verifying -> Healthy has one linearization point: atomic publication binding verified shadow identity, latest accepted authority, and next generation into the visible index pointer.

Generation increases strictly on successful publication. It does not increase on failed verification, aborted publication, quarantine, or retry.

Readers observe either the complete prior published generation (only while Healthy and authority-current) or the complete new generation. They never observe a partially switched pointer or unverified shadow.

### 8.4 Authority advance during cutover

If authority advances before the barrier is granted, the candidate is stale: fail closed, publish nothing, refresh from the latest owner observation, and retry within the bounded-round policy. Once the barrier is granted, the owner-defined admission order fixes the cutover boundary; the final bounded tail is drained and all D/I checks are repeated inside the barrier. If `T_admit_max` expires before grant, cancel the queued request; if `T_barrier_max` expires after grant, release the held barrier. Either timeout retains the old authoritative pointer, enters `Quarantined(latest_authority)`, reports `CutoverBudgetExhausted`, and denies reads. There is no best-effort publication of a nearly current index.

## 9. Fail-closed decision matrix

| Condition | State/result | Read behavior | Recovery |
|---|---|---|---|
| Authority unavailable | Quarantined | Deny | Bounded authority acquisition retry |
| Authority older than accepted | Quarantined | Deny | Wait for comparable current authority |
| Scope mismatch | Quarantined | Deny | Explicit scope migration |
| Partition missing | Affected scope quarantined | Deny | Repair source inventory; restart |
| Watermark gap | Affected scope quarantined | Deny | Re-snapshot or repair contiguous tail |
| Fence currentness unknown | Quarantined | Deny | Obtain D-authoritative currentness |
| Fence violation/resurrection | Quarantined | Deny | Remove fenced lineage and rebuild |
| Permission epoch unknown/stale | Affected authorization scope quarantined | Deny | Obtain I-authoritative permission state |
| Shadow validation failure | Quarantined | Deny | Discard shadow; bounded restart |
| Budget exhausted | Quarantined | Deny | Operator policy / later bounded retry |
| Cutover race | Quarantined(latest) | Deny | Refresh and restart |
| Persisted state unverifiable | Quarantined | Deny | Reconcile from authority sources |

A failure scoped to one partition must not widen to unrelated partitions without an explicit isolation policy. Conversely, one passing partition cannot prove a wider scope healthy.

## 10. Recovery, persistence, and observability

Persisted state is a recovery hint, not authority. On restart, revalidate stored authority against the current owner source before accepting persisted Healthy, CatchingUp, ShadowRebuilding, or Verifying state.

Reuse a persisted shadow only when authority identity, epoch, scope, base watermark, schema identity, and source lineage remain valid. Otherwise discard it or retain it as diagnostic-only data.

Required structured telemetry: controller identity and partition scope; previous/next state; typed transition reason; non-secret authority identity and epoch; base and tail watermarks; budget name, configured limit and usage; shadow identity and validation; prior/next generation; publication linearization outcome; failure class and retry eligibility.

Telemetry must not emit credentials, tokens, raw private content, or sensitive payloads. Logs are diagnostic evidence and never an alternate authority source.

## 11. Complexity-reduction constraints

The design is accepted only if it reduces independently mutable facts:
1. One tagged state owns phase-specific payload.
2. One authority snapshot is authoritative for an attempt.
3. One quarantine transition serves every caller.
4. One shadow identity exists per attempt.
5. Two typed watermarks describe base and tail.
6. One configurable budget bounds progress.
7. One atomic publication advances generation.
8. No boolean duplicates a state invariant.
9. No stale shadow survives quarantine as publishable state.
10. No retry silently reuses obsolete authority.

A parallel controller, second authority cache, unbounded retry loop, or independently mutable ready flag fails the net-complexity test.

## 12. Seven-question engineering gate

| Question | Required evidence |
|---|---|
| Q1: Single source of truth? | D/I/E/F/G matrix and typed authority tuple |
| Q2: Closed state space? | Five-state transition table; unknown transitions rejected |
| Q3: Fail-closed? | Complete failure matrix; only Healthy serves |
| Q4: Bounded convergence? | Monotonic snapshot base + bounded delta tail + ticketed FIFO anti-starvation barrier admission (`T_admit_max`) + bounded exclusive hold/release (`T_barrier_max`) |
| Q5: Explicit linearization? | One atomic publication point and monotonic generation |
| Q6: Reduced complexity? | No duplicated flags, quarantine functions, or authority caches |
| Q7: Verifiable? | Regression tests and telemetry for every transition/failure class |

Reviewers must answer all seven with source or test evidence. “Implementation will handle it” is not evidence.

## 13. Acceptance and regression test matrix

These tests are requirements for separately authorized implementation. This documentation-only change does not claim they have run.

| ID | Scenario | Required assertion |
|---|---|---|
| IH-01 | Healthy detects invalid replica | Immediate quarantine; reads denied; shadow invalidated |
| IH-02 | Quarantined observes newer valid authority | Refresh accepted; old shadow and catch-up payload cleared |
| IH-03 | Quarantined observes older authority | Regression rejected; remains quarantined |
| IH-04 | Atomic switch detects newer authority | No publication; quarantine uses latest authority |
| IH-05 | Refresh followed by catch-up | New attempt uses refreshed authority and new base watermark |
| IH-06 | Delta tail has gap or exceeds budget | No publication; bounded attempt invalidated |
| IH-07 | Fence advances during rebuild | Fenced lineage excluded; shadow discarded; reads denied |
| IH-08 | PermissionEpoch advances before cutover | Final authorization fails closed; no publication |
| IH-09 | All final checks pass | One atomic publication; generation increments exactly once |
| IH-10 | Restart from persisted intermediate state | Revalidate authority; never serve unverified persisted state |
| IH-11 | Continuous writes, continuing ForgetFence advancement, and competing admission load | Ticketed FIFO anti-starvation admission prevents later writes/ForgetFence requests overtaking an enqueued barrier; all pre-enqueue in-flight work drains; `BarrierGranted` occurs within `T_admit_max`; successful final verification/publication and `BarrierReleased` complete within `T_barrier_max`; `generation` strictly increases and no forgotten lineage is resurrected. Independently force either timer to expire and assert request cancellation/barrier release, unchanged old authoritative pointer, no publication, and fail-closed `Quarantined(latest_authority)`. |
| IH-12 | Partition comparability uses complete identity | Reject cursor ordering unless `(authority, epoch, tenant, shard/partition)` matches exactly; scalar `.value()` equality/order alone is insufficient |
| IH-13 | Explicit bounded retry under unchanged valid authority | Revalidate D/I authority, complete scope tuple, and cursor comparability; allocate a fresh independent budget; discard any prior shadow or catch-up payload; enter CatchingUp and converge cleanly under repeated retries, fail closed to Quarantined on permission or Fence drift, and fail closed to `Quarantined(latest_authority)` on repeated budget timeout with no stale publication |

### 13.1 Test quality

Each test records exact scope tuple, initial state, triggering observation, expected next state, payload invalidation, publication outcome, and generation outcome.

Tests assert negative behavior as well as successful transitions. A test checking only an error return, without checking retained authority and shadow eligibility, is insufficient.

Property/model tests should explore event reorderings, duplicate observations, authority regressions, and restart boundaries while preserving the types and scope rules in the transition table.

## 14. Implementation handoff and non-goals

The follow-up owner must read this contract and upstream D/I/E contracts before editing; implement the algebraic state/payload relation inside the existing memory-runtime boundary; add §13 regression coverage; preserve Fence and permission checks; report exact files, commands, exit codes and test counts; and keep every production source file below 1,000 lines.

This specification does not authorize source edits, crate creation, a new runtime service, or CI weakening.

Normative entrypoint navigation wiring into existing Layer-05 documents (`05-memory-runtime/runtime-overview.md` and mirrors, `05-memory-runtime/working-set-and-cache.md` and mirrors, and `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` and mirror) is explicitly deferred as a follow-up Owner F coordination item because those paths are concurrently occupied by OPEN PRs `#3046`, `#3246`, and `#3245`; PR `#3252` preserves strict zero-overlap and does not claim those entrypoint files were modified.

## 15. Conformance checklist

- [ ] All five states and every transition are represented.
- [ ] Only Healthy can serve reads.
- [ ] Every quarantine entry accepts and evaluates triggering authority.
- [ ] Authority refresh is monotonic and scope-bound.
- [ ] Quarantine invalidates shadow and catch-up eligibility.
- [ ] Catch-up preserves a monotonic validated Snapshot Base and consumes a bounded contiguous tail.
- [ ] Mandatory partition ticketed-FIFO write-quiescence/admission barrier is enforced with `L_quiesce`, `K_max`, `T_admit_max`, and `T_barrier_max`, cancelling queued requests on `T_admit_max` expiry, releasing held barriers on `T_barrier_max` expiry, and providing executable test evidence for both timeouts.
- [ ] Barrier drain revalidates D ForgetFence and I PermissionEpoch before atomic cutover.
- [ ] Verification checks D Fence and I permission currentness.
- [ ] Cutover has one atomic linearization point.
- [ ] Generation advances only after successful publication.
- [ ] Authority advance during cutover causes fail-closed quarantine.
- [ ] IH-01 through IH-13 have executable evidence.
- [ ] This documentation-only specification claims no source change.

## 16. Change control

Changes to state names, authority ownership, cursor comparability, quarantine semantics, watermark meaning, cutover linearization, or read eligibility are normative changes. They require Owner F review and impacted D/I/E/G owner review. Bilingual semantic parity must be maintained.

Operational budgets may be tuned without changing the state model only when units, measured basis, rollback behavior, and owner are recorded. A budget change must not weaken fail-closed conditions.

## 17. Evidence references

- Baseline: 3bb398e6f0df16377dda100061e5544ecfb274d5.
- State definitions: crates/memory-runtime/src/index_healing.rs:6-12.
- Drift-detection evidence: crates/memory-runtime/src/index_healing.rs:129-145.
- Quarantine semantics: crates/memory-runtime/src/index_healing.rs:147-156.
- Explicit retry entry: crates/memory-runtime/src/index_healing.rs:158-170.
- Baseline/target gap — `quarantine_with_authority()` (lines 153-156) currently overwrites `self.authority` directly. Monotonic authority acceptance and rollback/reversion rejection are normative target acceptance requirements of this contract and remain deferred to a later implementation phase.
- Baseline/target gap — `begin_catching_up()` (lines 158-170) currently checks only that the state is `Quarantined` and `authority` is present, then changes the state to `CatchingUp` and clears `caught_up`. Full D/I authority revalidation, scope comparability, an independent retry budget, and validation/cleanup of stale Shadow and catch-up payloads are normative target acceptance requirements of this contract and remain deferred to a later implementation phase.
- Atomic-switch evidence: crates/memory-runtime/src/index_healing.rs:288-333.
- Upstream cursor and Fence contracts remain owned by their respective normative documents.
