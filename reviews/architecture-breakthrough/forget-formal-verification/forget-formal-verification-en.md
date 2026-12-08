
# Forget Protocol Formal Verification Report

**Verdict: NOT READY FOR PRODUCTION SAFETY CERTIFICATION.**

- Revision: M21 Round 1
- Audit baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Governing contract: V3 architecture freeze
- Research scope: cross-authority Forget safety and model-to-implementation evidence

## 1. Executive Result

The V3 contract establishes the normative Forget architecture.

G's Applied persistence artifact remains a normative design draft pending cross-owner acceptance. Only a fresh Applied state accepted by G's Owner under the applicable current contract may be reused; a transport ACK is not Applied, and historical Applied state MUST NOT be treated as current reusable state.

This report evaluates the remaining verification questions without treating historical model results as current implementation proof.

The essential distinction is:

- T1 establishes immediate logical suppression and invalidation.
- T2 performs asynchronous physical cleanup.
- T1 completion does not depend on T2 completion.
- A physical-erasure claim must match the verified assurance level.

The historical decision set was Owner-approved; the current amended V3 contract text is Draft and pending Owner re-approval. Production safety is not thereby certified.

## 2. Frozen Forget Contract

### 2.1 T1 — Atomic Logical Suppression and Invalidation

T1 must atomically commit:

1. D Fence advancement.
2. Corresponding storage projection synchronization.
3. Index invalidation.
4. Durable physical-cleanup enqueue.

Only after this transaction commits may T1 be considered complete.

Affected reads and writes must fail closed after T1 commits.

T1 must not wait for:

- `VACUUM`.
- WAL checkpoint `TRUNCATE`.
- Global connection closure.
- Completion of asynchronous physical maintenance.

### 2.2 T2 — Asynchronous Physical Cleanup

T2 performs physical cleanup through an independently managed maintenance process.

Its scope includes applicable:

- SQLite artifacts.
- WAL and related files.
- Backup and snapshot retention.
- Index and projection cleanup.

T2 requires an already committed T1 Fence.

T2 must be retryable and independently auditable.

### 2.3 Assurance Levels

| Level | Meaning |
|---|---|
| L1 | Logical suppression |
| L2 | Logical suppression and invalidation guarantees |
| L3 | SQLite artifact purge under the approved cleanup scope |
| L4 | Media-level irrecoverability through validated encryption and key destruction |

Plaintext SQLite must not claim L4.

### 2.4 Authority and Transaction Constraints

The V3 contract requires:

- Sole D Fence persistence authority in `memory-event-store-sqlite`.
- Shared `SqliteUnitOfWork`.
- One physical SQLite database for Phase 1.
- No independent adapter transactions.
- No local projection becoming an alternative Fence authority.
- Fail-closed handling of unknown or stale control state.

## 3. Formal Verification Evidence

### 3.1 Historical Bounded Model

The earlier research used a Python breadth-first explicit-state enumerator.

Its reported abstraction included:

- One object.
- One lineage.
- One producer.
- One Fence generation.
- One index.
- One cache.
- One terminalization/receipt.
- One restore.

The historical safe-rule model reported 606 state/depth pairs explored through depth 10 without a modeled invariant violation.

Historical mutant traces included:

- Stale worker publication.
- Admission after Fence installation.
- Index rebuild after Forget.
- Cache repopulation after Forget.
- Restore from stale backup state.

These results are limited to the historical model.

They do not establish:

- V3 implementation conformance.
- SQLite transaction atomicity.
- T1/T2 operational correctness.
- Global producer or recipient completeness.
- Cross-process crash safety.
- Physical-erasure guarantees.

### 3.2 Required Model Coverage

The next model extension should explicitly distinguish:

1. Fence generation.
2. Permission epoch.
3. Producer registration high-water.
4. Canonical commit cursor.
5. Index watermark.
6. Context version.
7. T1 completion.
8. T2 completion.
9. Durable cleanup work.
10. Restore control-state overlay.

These values must not be compared or substituted across namespaces.

### 3.3 Required Safety Properties

| ID | Property | Required interpretation |
|---|---|---|
| F1 | No resurrection | A suppressed target cannot become eligible through stale restore or replay |
| F2 | No stale publication | A derivative cannot become visible across an invalidated Fence |
| F3 | Admission safety | Work admitted before or after Fence advancement follows the authoritative registration rules |
| F4 | Dependency completeness | All required dependencies must be registered before visibility |
| F5 | Visibility safety | Protected reads and deliveries must respect current authority state |
| F6 | Idempotency | Retries and repeated cleanup do not establish false completion |
| F7 | Restore fencing | Older snapshots cannot roll back control high-waters |
| F8 | Crash consistency | T1 atomicity and T2 recoverability survive relevant failure boundaries |

A model pass is conditional evidence about the modeled state space only.

## 4. Implementation and Acceptance Boundaries

The following evidence is still necessary:

### 4.1 Storage

- Actual shared transaction participation.
- No nested or independently committed adapter writes.
- Rollback verification.
- WAL and lock behavior.
- Crash recovery and restore testing.

### 4.2 Compiler and Publication

- Complete dependency registration.
- Final publication checks against current authority.
- No reuse of stale authorization or Fence receipts.
- Recovery and retry semantics.

### 4.3 Authorization and Consumers

- Current Permission verification.
- Retrieval disclosure enforcement.
- Context commit and delivery enforcement.
- Adapter reconnect and Applied-state semantics.

### 4.4 Physical Cleanup

- Independently auditable T2 execution.
- Retry behavior.
- Backup and snapshot scope.
- Evidence supporting the claimed L1–L4 level.

The V3 verification-status and RT acceptance tables remain authoritative for completion.

## 5. Open Questions

**OQ-01 — Model Scope**

Which additional state dimensions and concurrency bounds are necessary for a meaningful V3 Forget model?

**OQ-02 — Atomicity Evidence**

What reproducible tests establish that D Fence advancement, projection synchronization, index invalidation and cleanup enqueue participate in the same physical transaction?

**OQ-03 — Physical Erasure**

What evidence is required to substantiate the claimed T2 cleanup scope and distinguish L3 from L4?

## 6. Final Judgment

| Area | Disposition |
|---|---|
| V3 T1/T2 architecture | DECIDED |
| Sole D Fence authority | DECIDED |
| Shared SQLite UoW | DECIDED |
| Historical bounded model | Limited historical evidence |
| Full cross-module model | TO_VALIDATE |
| Production transaction conformance | TO_VALIDATE |
| Physical cleanup completion | TO_VALIDATE |
| Production safety certification | NOT ESTABLISHED |

**Final judgment: the frozen architecture defines a coherent Forget safety contract, but architecture approval and historical model results do not establish production safety.**
